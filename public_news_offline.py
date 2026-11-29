"""Offline normalized news/calendar contract; no RSS or calendar transport."""
from datetime import datetime, timezone, timedelta
from urllib.parse import urlsplit
import hashlib

def timestamp(value):
    if type(value) is not str or len(value)>40:
        raise ValueError("timestamp")
    t=datetime.fromisoformat(value.replace("Z","+00:00"))
    if t.tzinfo is None:
        raise ValueError("timezone required")
    return t.astimezone(timezone.utc)

def field(row,key,limit=300):
    v=row.get(key)
    if type(v) is not str or not v.strip() or len(v)>limit or any(ord(c)<32 for c in v):
        raise ValueError(key)
    return " ".join(v.split())

def normalize(news, events, now):
    now=timestamp(now)
    if any(type(x) is not list or len(x)>500 for x in (news,events)):
        raise ValueError("batch")
    articles={}
    calendar={}
    for row in news:
        if type(row) is not dict:
            raise ValueError("news row")
        title=field(row,"title")
        source=field(row,"source",100)
        url=field(row,"url",2048)
        u=urlsplit(url)
        if u.scheme!="https" or not u.hostname or u.username or u.password:
            raise ValueError("source URL")
        published=timestamp(row.get("published_at"))
        if published>now:
            raise ValueError("future publication")
        if now-published>timedelta(hours=48):
            continue
        key=hashlib.sha256(title.casefold().encode()).hexdigest()
        item={"title":title,"source":source,"url":url,"published_at":published.isoformat()}
        if key not in articles or item["published_at"]>articles[key]["published_at"]:
            articles[key]=item
    for row in events:
        if type(row) is not dict:
            raise ValueError("calendar row")
        if field(row,"impact",20).casefold()!="high":
            continue
        currency=field(row,"currency",3).upper()
        if len(currency)!=3 or not currency.isascii() or not currency.isalpha():
            raise ValueError("currency")
        title=field(row,"title")
        scheduled=timestamp(row.get("scheduled_at"))
        if not now-timedelta(hours=24)<=scheduled<=now+timedelta(days=7):
            continue
        key=(currency,title.casefold(),scheduled.isoformat())
        item={"source":"forex_factory_fixture","title":title,"currency":currency,"impact":"high","scheduled_at":scheduled.isoformat()}
        for name in ("actual","forecast","previous"):
            item[name]=None if row.get(name) is None else field(row,name,80)
        if key in calendar and calendar[key]!=item:
            raise ValueError("conflicting calendar duplicate")
        calendar[key]=item
    return {"mode":"OFFLINE_FIXTURE","news":sorted(articles.values(),key=lambda x:x["published_at"],reverse=True),"macro":sorted(calendar.values(),key=lambda x:x["scheduled_at"]),"recommendation_eligible":False,"stage2_complete":False}
