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
