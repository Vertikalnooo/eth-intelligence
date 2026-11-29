import unittest
from public_news_offline import normalize

class NewsTests(unittest.TestCase):
    now="2026-11-29T00:00:00Z"
    def article(self):
        return {"title":"ETH market update","source":"Fixture","url":"https://example.invalid/news","published_at":"2026-11-28T23:00:00Z"}
    def event(self):
        return {"title":"CPI","currency":"USD","impact":"High","scheduled_at":"2026-11-30T08:30:00-05:00","forecast":"2.5%"}
    def test_normalization(self):
        a=self.article()
        b=dict(a,title=" ETH   MARKET UPDATE ")
        e=self.event()
        result=normalize([a,b],[e,dict(e),dict(e,impact="Low")],self.now)
        self.assertEqual(len(result["news"]),1)
        self.assertEqual(len(result["macro"]),1)
        self.assertEqual(result["macro"][0]["scheduled_at"],"2026-11-30T13:30:00+00:00")
        self.assertIsNone(result["macro"][0]["actual"])
        self.assertFalse(result["recommendation_eligible"])
    def test_windows(self):
        result=normalize([dict(self.article(),published_at="2026-11-20T00:00:00Z")],[dict(self.event(),scheduled_at="2026-12-20T00:00:00Z")],self.now)
        self.assertEqual(result["news"],[])
        self.assertEqual(result["macro"],[])
    def test_invalid_news(self):
        for changes in ({"url":"javascript:alert(1)"},{"url":"https://user:pass@example.invalid"},{"published_at":"2026-11-30T00:00:00Z"},{"published_at":"2026-11-28T00:00:00"},{"title":""}):
            with self.assertRaises(ValueError): normalize([dict(self.article(),**changes)],[],self.now)
    def test_conflict(self):
        e=self.event()
        with self.assertRaises(ValueError): normalize([],[e,dict(e,forecast="3%")],self.now)
    def test_invalid_currency(self):
        with self.assertRaises(ValueError): normalize([],[dict(self.event(),currency="12X")],self.now)
