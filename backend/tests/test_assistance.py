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
        model.suggest.return_value = {"suggestion": "A fictional summer"}
        self.assertEqual(post(self.owner).json(), model.suggest.return_value)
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
                brief = {"task": task, "tone": tone, "text": "Visit our garden"}
                expected = "Specify the garden opening hours." if task in ADVICE else "Explore the garden"
                invalid = "Explore the garden" if task in ADVICE else "<bad>"
                with self.subTest(task=task, tone=tone), patch.object(
                        Ollama, "generate", side_effect=[{"suggestion": invalid}, {"suggestion": expected}]
                ) as generate:
                    response = self.client.post(self.path + "/assist", headers=self.owner, json=brief)
                    self.assertEqual(response.json(), {"suggestion": expected})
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
