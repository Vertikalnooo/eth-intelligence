"""Synthetic-only market depth and candles; no network transport."""
from decimal import Decimal
from public_market_offline import number

INTERVALS={"1d":86400000,"1h":3600000,"15m":900000,"5m":300000}

def candles(rows, interval, now_ms):
    if interval not in INTERVALS or type(now_ms) is not int or type(rows) is not list or not 1<=len(rows)<=1000:
        raise ValueError("candle envelope")
    step=INTERVALS[interval]
    result=[]
    previous=None
    for row in rows:
        if type(row) is not dict or row.get("s")!="ETH" or row.get("i")!=interval:
            raise ValueError("candle identity")
        t,T=row.get("t"),row.get("T")
        if type(t) is not int or type(T) is not int or t<0 or t%step or T!=t+step-1 or t>now_ms or (previous is not None and t!=previous+step):
            raise ValueError("candle timeline")
        o,h,l,c=[Decimal(number(row.get(k),positive=True)) for k in ("o","h","l","c")]
        if not l<=min(o,c)<=max(o,c)<=h:
            raise ValueError("OHLC range")
        result.append({"open_time":t,"close_time":T,"open":str(o),"high":str(h),"low":str(l),"close":str(c),"volume":number(row.get("v")),"closed":T<now_ms})
        previous=t
    return {"mode":"OFFLINE_FIXTURE","interval":interval,"candles":result,"recommendation_eligible":False}

def orderbook(payload, now_ms, max_age_ms=5000):
    if type(payload) is not dict or payload.get("coin")!="ETH" or type(now_ms) is not int or type(max_age_ms) is not int or max_age_ms<=0:
        raise ValueError("book identity")
    stamp=payload.get("time")
    if type(stamp) is not int or stamp<0 or not 0<=now_ms-stamp<=max_age_ms:
        raise ValueError("book timestamp")
    levels=payload.get("levels")
    if type(levels) is not list or len(levels)!=2:
        raise ValueError("book envelope")
    sides=[]
    for i,side in enumerate(levels):
        if type(side) is not list or not 1<=len(side)<=100:
            raise ValueError("book depth")
        parsed=[]
        for level in side:
            if type(level) is not dict or type(level.get("n")) is not int or level["n"]<=0:
                raise ValueError("book level")
            p=Decimal(number(level.get("px"),positive=True))
            q=Decimal(number(level.get("sz"),positive=True))
            if parsed and not (p<parsed[-1][0] if i==0 else p>parsed[-1][0]):
                raise ValueError("book ordering")
            parsed.append((p,q))
        sides.append(parsed)
    bid,ask=sides[0][0][0],sides[1][0][0]
    if bid>=ask:
        raise ValueError("crossed book")
    return {"mode":"OFFLINE_FIXTURE","best_bid":str(bid),"best_ask":str(ask),"spread":str(ask-bid),"spread_bps":str((ask-bid)*20000/(ask+bid)),"timestamp":stamp,"exchange_freshness_verified":False,"recommendation_eligible":False}
