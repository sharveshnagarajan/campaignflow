import os
from unittest import TestCase
from unittest.mock import Mock, patch

import test_governance
from backend.app import app
from backend.assistance import provider


class Assistance(TestCase):
    setUp = test_governance.Governance.setUp
    tearDown = test_governance.Governance.tearDown
    account = test_governance.Governance.account
    campaign = test_governance.Governance.campaign

    @patch.dict(os.environ, CF_OLLAMA_MODEL="")
    def test_local_only_review(self):
        self.campaign(False)
        path = self.path + "/assist"
        brief = {"text": "Fictional store", "task": "headline", "tone": "neutral"}
        post = lambda headers: self.client.post(path, headers=headers, json=brief)
        self.assertEqual(post(self.owner).status_code, 409)
        self.client.post(self.path + "/transition", headers=self.owner, json={"status": "draft"})
        self.assertEqual(post(self.owner).status_code, 503)
        model = Mock()
        app.dependency_overrides[provider] = lambda: model
        self.assertEqual(post(self.other).status_code, 403)
        model.suggest.assert_not_called()
        model.suggest.return_value = {"suggestion": "The fictional store"}
        self.assertEqual(post(self.owner).json(), dict(model.suggest.return_value, source="model", kind="copy", fallback=False))
        self.assertEqual(self.client.get(self.path + "/content", headers=self.owner).json()["version"], 1)
        model.suggest.return_value = {"suggestion": "<script>bad</script>"}
        self.assertEqual(post(self.owner).status_code, 503)
        model.suggest.side_effect = TimeoutError
        self.assertEqual(post(self.owner).status_code, 503)

    @patch.dict(os.environ, CF_OLLAMA_MODEL="qwen2.5:1.5b")
    def test_all_tasks(self):
        from typing import get_args
        from backend.assistance import Brief, GUIDANCE, ADVICE, Ollama

        self.campaign(False)
        self.client.post(self.path + "/transition", headers=self.owner, json={"status": "draft"})
        self.assertEqual(set(GUIDANCE), set(get_args(Brief.model_fields["task"].annotation)))
        for tone in ("formal", "friendly", "neutral"):
            for task in GUIDANCE:
                brief = {"task": task, "tone": tone, "text": "Visit our garden workshop. Register for a walk."}
                expected = {
                    "quality recommendations": "Specify the confirmed day so readers know when to attend.",
                    "improvements": "Explain how readers should complete the requested booking step.",
                    "cta": "Register for a walk",
                }.get(task, "Explore the garden workshop and register for a walk.")
                invalid = "Explore the garden" if task in ADVICE else "<bad>"
                with self.subTest(task=task, tone=tone), patch.object(
                        Ollama, "generate", side_effect=[{"suggestion": invalid}, {"suggestion": expected}]
                ) as generate:
                    response = self.client.post(self.path + "/assist", headers=self.owner, json=brief)
                    self.assertEqual(response.json(), {
                        "suggestion": expected, "source": "rules" if task in ADVICE else "model",
                        "kind": "advice" if task in ADVICE else "copy", "fallback": False})
                    if task in ADVICE:
                        generate.assert_not_called()
                        continue
                    self.assertEqual(generate.call_count, 2)
                    self.assertIn(GUIDANCE[task][0], generate.call_args.args[0]["system"])
        self.assertEqual(self.client.get(self.path + "/content", headers=self.owner).json()["version"], 1)

    @patch.dict(os.environ, CF_OLLAMA_MODEL="qwen2.5:1.5b")
    @patch("backend.assistance.HTTPConnection")
    def test_invalid_outputs_and_timeout(self, connection):
        import json
        from backend.assistance import Brief, Ollama

        brief = Brief(task="seo title", tone="neutral", text="Garden")
        conn = connection.return_value
        response = conn.getresponse.return_value
        response.status = 200
        for raw in ('{', '{"suggestion":"a","suggestion":"b"}', '{"suggestion":"ok","extra":1}',
                    '{"suggestion":false}', '{"suggestion":"   "}', '{"suggestion":"line\\nbreak"}',
                    json.dumps({"suggestion": "a" * 61})):
            response.read.return_value = json.dumps({"done": True, "response": raw}).encode()
            conn.reset_mock()
            with self.assertRaises(ValueError):
                Ollama().suggest(brief)
            self.assertEqual(conn.close.call_count, 2)
        conn.reset_mock()
        conn.request.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            Ollama().suggest(brief)
        self.assertEqual(conn.close.call_count, 1)


@patch.dict(os.environ, CF_OLLAMA_MODEL="qwen2.5:1.5b")
class CopyRegression(TestCase):
    source = "Join our evening pottery workshop. Reserve your seat online."

    def test_copy_rejections_and_retry(self):
        from backend.assistance import Brief, Ollama

        for task, invalid, valid in [
            ("headline", "Online Pottery Workshop", "Evening pottery workshop"),
            ("description", "The workshop is held online.", "Join the evening pottery workshop. Reserve a seat online."),
            ("cta", "Learn more!", "Reserve your spot online"),
            ("cta", "Book now", "Reserve your seat online"),
            ("rewrite", self.source.upper().replace(".", "!"), "Reserve your seat online for our evening pottery workshop."),
            ("tone", self.source, "Come to our evening pottery workshop. Reserve your seat online."),
        ]:
            brief = Brief(task=task, tone="friendly", text=self.source)
            with self.subTest(task=task), patch.object(Ollama, "generate", side_effect=[
                    {"suggestion": invalid}, {"suggestion": valid}]) as generate:
                self.assertEqual(Ollama().suggest(brief).suggestion, valid)
                self.assertEqual(generate.call_count, 2)

    def test_explicit_online_workshop(self):
        from backend.assistance import Brief, validate

        brief = Brief(task="headline", tone="formal", text="Online pottery workshop. Book online.")
        validate(brief, {"suggestion": "Online pottery workshop"})

    def test_improvements_opening(self):
        import re
        from backend.assistance import Brief, Ollama

        for tone in ("neutral", "friendly", "formal"):
            brief = Brief(task="improvements", tone=tone, text=self.source)
            advice = "Specify how readers can reserve their pottery seat online."
            with patch.object(Ollama, "generate", return_value={"suggestion": advice}) as generate:
                self.assertEqual(Ollama().suggest(brief).suggestion, advice)
                payload = generate.call_args.args[0]
                pattern = payload["format"]["properties"]["suggestion"]["pattern"]
                self.assertTrue(re.fullmatch(pattern, advice))
                self.assertFalse(re.fullmatch(pattern, "Reserve your seat online."))

    @patch("backend.assistance.monotonic")
    @patch("backend.assistance.HTTPConnection")
    def test_shared_deadline(self, connection, clock):
        from backend.assistance import Brief, Ollama

        brief = Brief(task="headline", tone="neutral", text=self.source)
        response = connection.return_value.getresponse.return_value
        response.status = 200
        for elapsed in (15, 20):
            connection.reset_mock()
            clock.return_value = 100

            def read(size):
                if response.read.call_count == 1:
                    clock.return_value += elapsed
                    return b'{}'
                clock.return_value += 6
                return b'{"done":true,"response":"{\\"suggestion\\":\\"Pottery workshop\\"}"}'

            response.read.side_effect = read
            with self.assertRaises(TimeoutError):
                Ollama().suggest(brief)
            self.assertEqual([c.kwargs["timeout"] for c in connection.call_args_list],
                             [20, 5] if elapsed == 15 else [20])

    def test_event_and_reservation_roles(self):
        from backend.assistance import Brief, CopyError, validate

        cases = [
            ("Attend an online design lecture. Call to register.",
             "Online design lecture", "Register online for the design lecture"),
            ("Visit the museum in person. Book tickets online.",
             "Visit the museum in person", "Online museum tour"),
            ("Register online for a trail walk at Cedar Park.",
             "Online registration for the trail walk", "Join the trail walk online"),
            ("Reserve a seat for an online cooking class.",
             "Online cooking class", "Reserve a seat online"),
            ("Join an online course. Register online.",
             "Register online for our online course", "In-person course"),
            ("Attend a robotics session. Reserve a place online.",
             "Reserve online for the robotics session", "The robotics session is held online"),
        ]
        for source, good, bad in cases:
            with self.subTest(source=source):
                brief = Brief(task="headline", tone="neutral", text=source)
                validate(brief, {"suggestion": good})
                with self.assertRaises(CopyError):
                    validate(brief, {"suggestion": bad})

    def test_unsupported_details_and_lost_intent(self):
        from backend.assistance import Brief, CopyError, validate

        source = "See the evening exhibition in July. Contact the gallery to book a visit."
        for task, suggestion in [
            ("headline", "Book a gallery visit online"),
            ("quality recommendations", "Specify that the exhibition is an online event."),
            ("improvements", "Specify that booking includes access to the studio."),
            ("headline", "See the exhibition this evening"),
            ("headline", "See the exhibition in July at River Square"),
            ("headline", "Book via email"),
            ("seo title", "July exhibition availability"),
            ("headline", "Limited seats on July 17"),
            ("summary", "See the evening exhibition in July."),
            ("rewrite", "Contact the gallery to book an evening exhibition visit."),
            ("tone", "Book a visit to the evening exhibition in July."),
        ]:
            with self.subTest(suggestion=suggestion), self.assertRaises(CopyError):
                validate(Brief(task=task, tone="formal", text=source), {"suggestion": suggestion})

    def test_synthetic_diagnostics_and_retry(self):
        from backend.assistance import Brief, Ollama
        from verify_local_ai import trace_attempts

        brief = Brief(task="headline", tone="formal", text="Call to book a lighthouse tour.")
        prompts = []

        def generate(instance, payload, deadline):
            prompts.append(payload["system"])
            return {"suggestion": "Secret online tour" if len(prompts) == 1 else "Lighthouse tour"}

        with patch.object(Ollama, "generate", generate), trace_attempts() as events:
            self.assertEqual(Ollama().suggest(brief).suggestion, "Lighthouse tour")
        self.assertEqual(events, [{"stage": "validation", "reason": "online role"}, {"stage": "accepted"}])
        self.assertNotIn("online", prompts[0])
        self.assertIn("contiguous topic phrase", prompts[1])
        self.assertNotIn("Secret", prompts[1])
        with patch.object(Ollama, "generate", return_value={"suggestion": 42}), trace_attempts() as events:
            with self.assertRaises(ValueError):
                Ollama().suggest(brief)
        self.assertEqual([event["reason"] for event in events], ["schema", "schema"])

    def test_preserve_actions_and_restrictions(self):
        from backend.assistance import Brief, CopyError, validate

        brief = Brief(task="rewrite", tone="neutral", text="Contact reception to book a tour in March.")
        validate(brief, {"suggestion": "In March, contact reception to schedule a tour."})
        brief = Brief(task="summary", tone="formal", text="No seats available for the Saturday concert.")
        with self.assertRaises(CopyError):
            validate(brief, {"suggestion": "Seats available for the Saturday concert."})

    def test_two_unsafe_attempts_fail_closed(self):
        from backend.assistance import Brief, CopyError, Ollama
        from verify_local_ai import trace_attempts

        brief = Brief(task="description", tone="neutral",
                      text="Attend the evening recital. Reserve tickets online.")
        with patch.object(Ollama, "generate", side_effect=[
                {"suggestion": "Attend the online recital. Reserve tickets."},
                {"suggestion": "Attend the evening recital tonight. Reserve tickets online."}
        ]), trace_attempts() as events, self.assertRaises(CopyError):
            Ollama().suggest(brief)
        self.assertEqual([event["reason"] for event in events], ["online role", "unsupported timing"])


@patch.dict(os.environ, CF_OLLAMA_MODEL="qwen2.5:1.5b")
class Hybrid(TestCase):
    setUp = test_governance.Governance.setUp
    tearDown = test_governance.Governance.tearDown
    account = test_governance.Governance.account
    campaign = test_governance.Governance.campaign

    def draft(self):
        self.campaign(False)
        self.client.post(self.path + "/transition", headers=self.owner, json={"status": "draft"})

    def request(self, task, text, tone="neutral", headers=None):
        return self.client.post(self.path + "/assist", headers=headers or self.owner,
                                json={"task": task, "tone": tone, "text": text})

    @patch("backend.assistance.Ollama.generate")
    def test_missing_details_across_tones(self, generate):
        self.draft()
        cases = [
            ("quality recommendations", "Attend the remote science seminar at noon.", "confirmed day"),
            ("quality recommendations", "Visit the book festival at Rowan Park on August 17.", "start time"),
            ("quality recommendations", "Join the dance class on Friday at 7 pm.", "where"),
            ("improvements", "Join the robotics clinic. Register for a place.", "how"),
            ("improvements", "Explore the sculpture exhibition. Book tickets online.", "where"),
            ("improvements", "Email the club to register for the race.", "details"),
            ("improvements", "Fresh seasonal produce from local farms.", "next"),
        ]
        for task, text, expected in cases:
            for tone in ("friendly", "neutral", "formal"):
                with self.subTest(text=text, tone=tone):
                    result = self.request(task, text, tone).json()
                    self.assertEqual(result.get("source"), "rules", result)
                    self.assertEqual(result["kind"], "advice")
                    self.assertFalse(result["fallback"])
                    self.assertIn(expected, result["suggestion"])
        self.assertEqual(self.request("improvements", cases[3][1], headers=self.other).status_code, 403)
        for text in ("Attend the online jazz lecture on Sunday at noon. Register at example.org.",
                     "Join the film screening at Pine Hall on 18 May at 6 pm. Book online at example.org.",
                     "No booking required for the concert.", "1234"):
            for task in ("improvements", "quality recommendations"):
                with self.subTest(text=text, task=task):
                    self.assertEqual(self.request(task, text).status_code, 503)
        generate.assert_not_called()

    def test_model_only_and_hybrid_accounting(self):
        from backend.assistance import Ollama, model_only
        from verify_local_ai import trace_attempts

        self.draft()
        source = "Attend the evening coding workshop at Maple Hall. Book tickets online."
        with patch.object(Ollama, "generate", return_value={"suggestion": "Online coding workshop"}):
            with patch("backend.assistance.compose", model_only), trace_attempts() as events:
                self.assertEqual(self.request("headline", source).status_code, 503)
            self.assertEqual(len(events), 2)
            with trace_attempts() as events:
                result = self.request("headline", source).json()
            self.assertEqual([e.get("reason") for e in events], ["online role", "online role"])
            self.assertEqual(result, {"source": "rules", "kind": "copy", "fallback": True,
                                      "suggestion": "Attend the evening coding workshop at Maple Hall"})
        self.assertEqual(self.client.get(self.path + "/content", headers=self.owner).json()["version"], 1)

    def test_source_only_fallbacks(self):
        from backend.assistance import Ollama, words

        self.draft()
        for text in ("Join our cloud computing lecture on Friday. Reserve your seat online.",
                     "Attend the online music workshop. Email reception to register.",
                     "Visit the art exhibition at Cedar Hall. Book tickets online."):
            for tone in ("formal", "neutral", "friendly"):
                for task in ("cta", "rewrite", "summary", "seo description", "headline", "seo title"):
                    with self.subTest(task=task, text=text, tone=tone), patch.object(
                            Ollama, "generate", return_value={"suggestion": "Free tours in Paris"}):
                        result = self.request(task, text, tone).json()
                        self.assertEqual(result.get("source"), "rules", result)
                        self.assertTrue(result["fallback"])
                        self.assertNotEqual(words(result["suggestion"]), words(text))
                        self.assertLessEqual(set(words(result["suggestion"])), set(words(text)) | {"and"})
                        if task == "cta":
                            self.assertEqual(result["suggestion"], text.split(". ")[1].rstrip("."))

    def test_unsafe_failures(self):
        from backend.assistance import Ollama

        self.draft()
        for task, text in [
            ("rewrite", "Visit the wetlands."),
            ("tone", "Join the online lecture. Book a place."),
            ("headline", "Visit the book fair only if invited. Book a place."),
            ("summary", "Join the weekend workshop. Register before Friday."),
            ("cta", "Attend the design seminar. Contact the regional registration office to request a ticket."),
        ]:
            with self.subTest(task=task), patch.object(Ollama, "generate", return_value={
                    "suggestion": text if task in {"tone", "rewrite"} else "Paris by phone"}):
                self.assertEqual(self.request(task, text).status_code, 503)
        with patch.object(Ollama, "generate", side_effect=TimeoutError):
            self.assertEqual(self.request("cta", "Join the autumn festival. Reserve your seat.").status_code, 503)

    def test_timing_subject_and_method_stay_attached(self):
        from backend.assistance import Brief, CopyError, validate

        text = "Visit the botanic garden on Saturday. Register for a guided walk."
        for task, invalid in [
            ("summary", "On Saturday register for a guided walk at the botanic garden."),
            ("description", "Visit the botanic garden on Saturday to register for a guided walk."),
            ("tone", "Register for a guided walk on Saturday."),
            ("rewrite", "Visit the botanic garden on Saturday. Register for a guided walk!"),
            ("headline", "Botanic garden in Eastwood"),
            ("cta", "Visit the garden"),
        ]:
            with self.subTest(task=task), self.assertRaises(CopyError):
                validate(Brief(task=task, text=text, tone="friendly"), {"suggestion": invalid})
        self.draft()
        for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"):
            with self.subTest(day=day):
                self.assertIn("start time", self.request(
                    "quality recommendations", text.replace("Saturday", day)).json()["suggestion"])

    def test_metadata_and_deadline_cannot_be_bypassed(self):
        from backend.assistance import Brief, Ollama, compose

        self.draft()
        source = "Join the cycling workshop. Register for a place."
        with patch.object(Ollama, "generate", return_value={"suggestion": "Cycling workshop", "source": "rules"}):
            self.assertEqual(self.request("headline", source).status_code, 503)
        model = Mock()
        model.suggest.return_value = {"suggestion": "Invented new location"}
        with patch("backend.assistance.monotonic", side_effect=[10, 31]), self.assertRaises(TimeoutError):
            compose(Brief(task="headline", tone="neutral", text=source), model)
        self.assertEqual(model.suggest.call_args.kwargs["deadline"], 30)

    def test_benchmark_totals(self):
        from verify_local_ai import totals

        rows = [
            {"status": 200, "attempts": 1, "result": {"source": "rules", "kind": "copy", "fallback": True}},
            {"status": 200, "attempts": 0, "result": {"source": "rules", "kind": "advice", "fallback": False}},
            {"status": 200, "attempts": 2, "result": {"source": "model", "kind": "copy", "fallback": False}},
            {"status": 503, "attempts": 2},
        ]
        self.assertEqual(totals(rows), {"requests": 4, "model_first_pass": 0, "model_success": 1,
                                        "http_success": 3, "rule_advice": 1, "rule_fallback": 1,
                                        "failures": 1})

    def test_safe_transformations(self):
        from backend.assistance import Ollama, online_roles

        self.assertEqual(online_roles("book museum tickets online"), {"booking"})
        self.draft()
        for task, tone, text, expected in [
            ("description", "neutral", "Attend the film screening on Thursday. Book tickets online.",
             "On Thursday, attend the film screening. Book tickets online."),
            ("description", "friendly", "Join our sculpture class. Call reception to register.",
             "Join us for the sculpture class. Call reception to register."),
            ("description", "formal", "Visit the textile exhibition in September. Register by email.",
             "In September, visit the textile exhibition. Register by email."),
            ("cta", "neutral", "Attend a painting class. Call the school to book a class.",
             "Call the school for class booking"),
            ("tone", "formal", "Join our poetry reading. Email reception to register.",
             "Join our poetry reading. Please email reception to register."),
        ]:
            with self.subTest(task=task, text=text), patch.object(
                    Ollama, "generate", return_value={"suggestion": "Free entry in Rome"}):
                result = self.request(task, text, tone).json()
                self.assertEqual(result, {"source": "rules", "fallback": True, "kind": "copy",
                                          "suggestion": expected})
