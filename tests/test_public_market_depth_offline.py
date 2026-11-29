import unittest
from public_market_depth_offline import candles, orderbook, INTERVALS

class DepthTests(unittest.TestCase):
    def candle(self,i):
        return {"s":"ETH","i":i,"t":0,"T":INTERVALS[i]-1,"o":"2000","h":"2100","l":"1900","c":"2050","v":"10"}
    def book(self):
        return {"coin":"ETH","time":1000,"levels":[[{"px":"2000","sz":"2","n":1}],[{"px":"2001","sz":"3","n":2}]]}
    def test_intervals(self):
        for i,step in INTERVALS.items():
            self.assertTrue(candles([self.candle(i)],i,step)["candles"][0]["closed"])
            self.assertFalse(candles([self.candle(i)],i,0)["candles"][0]["closed"])
    def test_bad_candles(self):
        for k,v in (("s","BTC"),("h","1900"),("v","-1"),("T",1),("t",True)):
            row=self.candle("5m")
            row[k]=v
            with self.assertRaises(ValueError): candles([row],"5m",300000)
        with self.assertRaises(ValueError): candles([self.candle("5m")]*2,"5m",300000)
    def test_book(self):
        result=orderbook(self.book(),1001)
        self.assertEqual(result["spread"],"1")
        self.assertFalse(result["recommendation_eligible"])
    def test_stale_future(self):
        for now in (999,6001):
            with self.assertRaises(ValueError): orderbook(self.book(),now)
    def test_bad_book(self):
        for k,v in (("px","1999"),("sz","0"),("n",True)):
            p=self.book()
            p["levels"][1][0][k]=v
            with self.assertRaises(ValueError): orderbook(p,1001)
        p=self.book()
        p["levels"][0].append(p["levels"][0][0].copy())
        with self.assertRaises(ValueError): orderbook(p,1001)
