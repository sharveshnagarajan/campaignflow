"""Manual authenticated benchmark using disposable campaigns and synthetic copy."""
import json
import os
import time
from http.client import HTTPConnection
from unittest import TestCase
from unittest.mock import patch

import test_governance
from backend.assistance import GUIDANCE, Ollama


def loaded_bytes(model):
    conn = HTTPConnection("127.0.0.1", 11434, timeout=5)
    try:
        conn.request("GET", "/api/ps")
        models = json.loads(conn.getresponse().read(65536))["models"]
        return next((m["size"] for m in models if m["name"] == model), None)
    finally:
        conn.close()


class LocalBenchmark(TestCase):
    setUp = test_governance.Governance.setUp
    tearDown = test_governance.Governance.tearDown
    account = test_governance.Governance.account
    campaign = test_governance.Governance.campaign

    def test_model(self):
        model = os.environ["CF_OLLAMA_MODEL"]
        loaded_bytes(model)
        self.campaign(False)
        self.client.post(self.path + "/transition", headers=self.owner, json={"status": "draft"})
        examples = [
            ("neutral", "Visit our community garden on Saturday. Register for a guided walk."),
            ("friendly", "Join our evening pottery workshop. Reserve your seat online."),
            ("formal", "Explore the library archive in June. Contact the library to book a tour."),
        ]
        failures = 0
        for tone, text in examples:
            for task in GUIDANCE:
                brief = {"task": task, "tone": tone, "text": text}
                with patch.object(Ollama, "generate", autospec=True, side_effect=Ollama.generate) as call:
                    start = time.perf_counter()
                    response = self.client.post(self.path + "/assist", headers=self.owner, json=brief)
                    elapsed = round(time.perf_counter() - start, 3)
                print(json.dumps(dict(brief, status=response.status_code, seconds=elapsed,
                                      attempts=call.call_count, loaded_bytes=loaded_bytes(model),
                                      result=response.json())), flush=True)
                failures += response.status_code != 200 or not call.called
        self.assertEqual(self.client.get(self.path + "/content", headers=self.owner).json()["version"], 1)
        self.assertEqual(failures, 0)
