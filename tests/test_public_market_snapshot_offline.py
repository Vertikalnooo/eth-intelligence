import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from public_market_snapshot_offline import SnapshotCache
from public_market_depth_offline import INTERVALS

class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.now=100
        self.cache=SnapshotCache(lambda:self.now)
    def fixture(self):
        context=json.dumps([{"universe":[{"name":"ETH"}]},[{"markPx":"2000","funding":"0","openInterest":"1","dayNtlVlm":"2"}]]).encode()
        series={i:[{"s":"ETH","i":i,"t":0,"T":step-1,"o":"2000","h":"2001","l":"1999","c":"2000","v":"1"}] for i,step in INTERVALS.items()}
        book={"coin":"ETH","time":1000,"levels":[[{"px":"1999","sz":"1","n":1}],[{"px":"2001","sz":"1","n":1}]]}
        return dict(context=context,series=series,book=book,now_ms=1000)
    def test_snapshot(self):
        self.assertTrue(self.cache.ingest(**self.fixture()))
        data=self.cache.read()
        self.assertFalse(data["recommendation_eligible"])
        self.assertEqual(set(data["charts"]),set(INTERVALS))
        data["market"]["mark_price"]="0"
        self.assertEqual(self.cache.read()["market"]["mark_price"],"2000")
        self.now+=5
        self.assertIsNone(self.cache.read())
        self.assertFalse(self.cache.status()["cache_valid"])
    def test_budget(self):
        self.assertTrue(self.cache.ingest(**self.fixture()))
        self.assertFalse(self.cache.ingest(**self.fixture()))
        self.now+=15
        self.assertTrue(self.cache.ingest(**self.fixture()))
    def test_atomic_failure(self):
        self.assertTrue(self.cache.ingest(**self.fixture()))
        self.now+=15
        p=self.fixture()
        del p["series"]["1d"]
        self.assertFalse(self.cache.ingest(**p))
        self.assertIsNone(self.cache.read())
        self.assertEqual(self.cache.status()["retry_after_seconds"],30)
    def test_429(self):
        for delay in (60,120,240,480,900,900):
            self.assertFalse(self.cache.ingest(status=429))
            self.assertEqual(self.cache.status()["retry_after_seconds"],delay)
            self.now+=delay
        self.assertTrue(self.cache.ingest(**self.fixture()))
        self.now+=15
        self.cache.ingest(status=429)
        self.assertEqual(self.cache.status()["retry_after_seconds"],60)
    def test_503(self):
        self.assertFalse(self.cache.ingest(status=503))
        self.assertEqual(self.cache.status()["retry_after_seconds"],30)
        self.assertIsNone(self.cache.read())
    def test_concurrency(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(lambda _:self.cache.ingest(**self.fixture()),range(20)))
        self.assertEqual(sum(results),1)
    def test_clock_regression(self):
        self.assertTrue(self.cache.ingest(**self.fixture()))
        self.now-=1
        self.assertIsNone(self.cache.read())
