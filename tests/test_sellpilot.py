import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import sellpilot


class TestIntent(unittest.TestCase):
    def test_price_hinglish(self):
        intent, _ = sellpilot.detect_intent("Bhaiya is kurti ka price kya hai?")
        self.assertEqual(intent, "price")

    def test_complaint_beats_order(self):
        # A complaint must never receive a sales pitch.
        intent, _ = sellpilot.detect_intent("Product kharab hai, refund chahiye, order cancel karo")
        self.assertEqual(intent, "complaint")

    def test_discount_beats_price(self):
        intent, _ = sellpilot.detect_intent("Rate kam karo, best price batao")
        self.assertEqual(intent, "discount")

    def test_unknown(self):
        intent, keyword = sellpilot.detect_intent("Nice page bro")
        self.assertEqual(intent, "unknown")
        self.assertIsNone(keyword)


class TestLanguage(unittest.TestCase):
    def test_hinglish(self):
        self.assertEqual(
            sellpilot.detect_language("Bhaiya delivery kab tak hogi, mujhe chahiye"),
            "hinglish")

    def test_english(self):
        self.assertEqual(
            sellpilot.detect_language("What is the price of the earbuds?"),
            "english")


class TestDraft(unittest.TestCase):
    def test_price_reply_uses_catalog(self):
        draft = sellpilot.draft_reply(
            {"customer": "priya", "text": "Kurti ka price kya hai bhaiya?"},
            sellpilot.DEMO_CATALOG, shop="Test Shop")
        self.assertEqual(draft["product"], "Cotton Kurti")
        self.assertIn("₹799", draft["draft_reply"])
        # Price question about a specific product = hot lead (70 + 10).
        self.assertEqual(draft["lead"], "hot")

    def test_order_is_hot(self):
        draft = sellpilot.draft_reply(
            {"customer": "rohit", "text": "Earbuds order karna hai"},
            sellpilot.DEMO_CATALOG)
        self.assertEqual(draft["lead"], "hot")

    def test_never_auto_sends(self):
        draft = sellpilot.draft_reply(
            {"customer": "x", "text": "Hello"}, sellpilot.DEMO_CATALOG)
        self.assertIn("never auto-sends", draft["status"])

    def test_follow_ups_skip_complaints(self):
        result = sellpilot.process_inbox(sellpilot.DEMO_INBOX, sellpilot.DEMO_CATALOG)
        customers = [f["customer"] for f in result["follow_ups"]]
        self.assertNotIn("kavita.r", customers)  # complaint, not a sales follow-up
        self.assertIn("rohit_k", customers)      # hot order lead

    def test_hottest_first(self):
        result = sellpilot.process_inbox(sellpilot.DEMO_INBOX, sellpilot.DEMO_CATALOG)
        scores = [d["lead_score"] for d in result["drafts"]]
        self.assertEqual(scores, sorted(scores, reverse=True))


if __name__ == "__main__":
    unittest.main()
