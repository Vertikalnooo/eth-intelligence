"""Offline snapshot coordinator. Accepts synthetic fixtures only; no transport."""
import threading
import time
from copy import deepcopy
from public_market_offline import parse_context
from public_market_depth_offline import candles, orderbook, INTERVALS

class SnapshotCache:
    def __init__(self, clock=time.monotonic):
        self.clock=clock
        self.lock=threading.Lock()
        self.cached=None
        self.received=None
        self.next_attempt=0
        self.strikes=0

    def status(self):
        with self.lock:
            now=self.clock()
            valid=self.cached is not None and 0<=now-self.received<5
            return {"mode":"OFFLINE_FIXTURE","cache_valid":valid,
                    "retry_after_seconds":max(0,self.next_attempt-now),
                    "recommendation_eligible":False,"stage2_complete":False}

    def read(self):
        with self.lock:
            now=self.clock()
            if self.cached is None or not 0<=now-self.received<5:
                return None
            return deepcopy(self.cached)

    def ingest(self, *, context=None, series=None, book=None, now_ms=None, status=200):
        with self.lock:
            now=self.clock()
            if now<self.next_attempt:
                return False
            self.cached=None
            self.received=None
            self.next_attempt=now+15
            if status==429:
                self.strikes=min(self.strikes+1,5)
                self.next_attempt=now+min(900,60*2**(self.strikes-1))
                return False
            if status!=200:
                self.next_attempt=now+30
                return False
            try:
                if type(series) is not dict or set(series)!=set(INTERVALS):
                    raise ValueError("missing intervals")
                market=parse_context(context)
                charts={i:candles(series[i],i,now_ms) for i in INTERVALS}
                depth=orderbook(book,now_ms)
                # A historical series must reach the current or preceding candle.
                for i,chart in charts.items():
                    if now_ms-chart["candles"][-1]["close_time"]>INTERVALS[i]:
                        raise ValueError("stale candle series")
                end=self.clock()
                if not 0<=end-now<5:
                    raise ValueError("processing deadline")
            except (ValueError,TypeError,KeyError,ArithmeticError,RecursionError):
                self.next_attempt=self.clock()+30
                return False
            self.cached={"schema_version":1,"mode":"OFFLINE_FIXTURE",
                         "market":market,"charts":charts,"orderbook":depth,
                         "exchange_freshness_verified":False,
                         "recommendation_eligible":False,"stage2_complete":False}
            self.received=now
            self.strikes=0
            self.next_attempt=end+15
            return True
