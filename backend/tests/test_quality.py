import unittest
from backend.quality import validate_campaign

class QualityTests(unittest.TestCase):
    def setUp(self):
        self.draft = dict(title="Summer", description="New collection", brand="Demo",
                          headline="Discover summer", cta_url="https://example.com/shop")

    def test_valid(self):
        self.assertEqual(validate_campaign(self.draft), [])

    def test_missing_fields(self):
        self.assertEqual(len(validate_campaign({})), 5)

    def test_unsafe_urls(self):
        for url in ("javascript:alert(1)", "http://example.com", "https://user:pass@example.com",
                    "https://", "https://[", None, "https://example.com/a b"):
            with self.subTest(url=url):
                self.assertTrue(any(f["field"] == "cta_url" for f in
                                    validate_campaign(dict(self.draft, cta_url=url))))

    def test_blank_title(self):
        self.assertEqual(validate_campaign(dict(self.draft, title="  "))[0]["field"], "title")
