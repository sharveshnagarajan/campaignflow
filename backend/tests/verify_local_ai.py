"""Manual authenticated benchmark using disposable campaigns and synthetic copy."""
import json
import os
import sys
import time
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException as ProtocolError
from unittest import TestCase
from unittest.mock import patch

from fastapi import HTTPException
from pydantic import ValidationError

import test_governance
from backend.assistance import ADVICE, CopyError, GenerationError, GUIDANCE, Ollama, compose, model_only, validate


def rejection(error):
    # Only controlled categories leave the synthetic test. Exception strings can contain inputs.
    if isinstance(error, (CopyError, GenerationError)):
        return str(error)
    if isinstance(error, ValidationError):
        return "schema"
    if isinstance(error, json.JSONDecodeError):
        return "json"
    if isinstance(error, TimeoutError):
        return "timeout"
    if isinstance(error, (OSError, HTTPException, ProtocolError)):
        return "transport"
    return "invalid envelope or duplicate field"


@contextmanager
def trace_attempts():
    events = []
    generate = Ollama.generate

    def traced_generate(self, payload, deadline):
        event = {"stage": "generation"}
        events.append(event)
        try:
            data = generate(self, payload, deadline)
        except Exception as error:
            event["reason"] = rejection(error)
            raise
        event["stage"] = "validation"
        return data

    def traced_validate(brief, data):
        # Only attribute the first validation after generation to that attempt.
        if not events or events[-1] != {"stage": "validation"}:
            return validate(brief, data)
        try:
            result = validate(brief, data)
        except Exception as error:
            events[-1]["reason"] = rejection(error)
            raise
        events[-1]["stage"] = "accepted"
        return result

    with patch.object(Ollama, "generate", traced_generate), patch(
            "backend.assistance.validate", traced_validate):
        yield events


def loaded_bytes(model):
    conn = HTTPConnection("127.0.0.1", 11434, timeout=5)
    try:
        conn.request("GET", "/api/ps")
        models = json.loads(conn.getresponse().read(65536))["models"]
        return next((m["size"] for m in models if m["name"] == model), None)
    finally:
        conn.close()


def totals(rows):
    """Count accepted model outputs from server provenance, never from attempt counts alone."""
    accepted = [r for r in rows if r["status"] == 200]
    model = [r for r in accepted if r["result"]["source"] == "model"]
    return {
        "requests": len(rows),
        "http_success": len(accepted),
        "model_first_pass": sum(r["attempts"] == 1 for r in model),
        "model_success": len(model),
        "rule_advice": sum(r["result"]["source"] == "rules" and r["result"]["kind"] == "advice"
                           for r in accepted),
        "rule_fallback": sum(r["result"]["fallback"] for r in accepted),
        "failures": len(rows) - len(accepted),
    }


class LocalBenchmark(TestCase):
    setUp = test_governance.Governance.setUp
    tearDown = test_governance.Governance.tearDown
    account = test_governance.Governance.account
    campaign = test_governance.Governance.campaign

    def test_model(self):
        model = os.environ["CF_OLLAMA_MODEL"]
        self.assertEqual(model, "qwen2.5:1.5b")
        loaded_bytes(model)
        self.campaign(False)
        self.client.post(self.path + "/transition", headers=self.owner, json={"status": "draft"})
        examples = [
            ("neutral", "Visit our community garden on Saturday. Register for a guided walk."),
            ("friendly", "Join our evening pottery workshop. Reserve your seat online."),
            ("formal", "Explore the library archive in June. Contact the library to book a tour."),
        ]
        if os.getenv("CF_AI_MATRIX") == "1":
            texts = [text for _, text in examples] + [
                "Attend the online astronomy lecture on Tuesday. Email the observatory to register.",
                "Visit the textile exhibition at Willow Hall on Friday. Book tickets online.",
                "Join the outdoor choir rehearsal on May 6 at noon. Call reception to reserve a seat.",
            ]
            examples = [(tone, text) for text in texts for tone in ("neutral", "friendly", "formal")]
        for mode, handler in (("model_only", model_only), ("hybrid", compose)):
            rows = []
            # This bypass exists only in the manual benchmark process, never in the API.
            with patch("backend.assistance.compose", handler):
                for tone, text in examples:
                    for task in GUIDANCE:
                        brief = {"task": task, "tone": tone, "text": text}
                        with trace_attempts() as events:
                            start = time.perf_counter()
                            response = self.client.post(self.path + "/assist", headers=self.owner, json=brief)
                            elapsed = round(time.perf_counter() - start, 3)
                        result = response.json()
                        row = dict(brief, mode=mode, status=response.status_code,
                                   seconds=elapsed, attempts=len(events), diagnostics=events,
                                   loaded_bytes=loaded_bytes(model), result=result)
                        rows.append(row)
                        print(json.dumps(row), flush=True)
                        with self.subTest(mode=mode, **brief):
                            self.assertEqual(bool(events), mode == "model_only" or task not in ADVICE)
                            self.assertIn(response.status_code, (200, 503))
                            if response.status_code == 200:
                                if mode == "model_only":
                                    self.assertEqual(result["source"], "model")
                                    self.assertFalse(result["fallback"])
                                elif task in ADVICE:
                                    self.assertEqual(result["source"], "rules")
                                else:
                                    self.assertEqual(result["fallback"], result["source"] == "rules")
            print(mode, json.dumps(totals(rows)), file=sys.stderr)
        self.assertEqual(self.client.get(self.path + "/content", headers=self.owner).json()["version"], 1)
