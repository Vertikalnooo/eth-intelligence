# Roadmap Recovery
Stage 2 OPEN. Stage 3 not started. PR #39 preserved.
Base 11d0a604. Production remains SAFE_BASELINE.
The new parsers are transport-free, synthetic-only and not imported by app.py.
Public ETH perpetual context: mark, funding, open interest, daily notional volume.
Candle intervals: 1d, 1h, 15m, 5m. Book: ordered levels, bid/ask, spread.
Timestamp validation is relative to a supplied clock, not authenticated exchange freshness.
No wallet, private API, trading, credentials, scheduler or network access.
Future transport requires explicit approval, fixed public endpoint and request types,
TLS, response size and timeout bounds, shared request budget, single-flight cache,
429 cooldown and fail-closed errors. No automatic retries or startup requests.
Do not equate offline schema tests with live exchange compatibility.
UI source not found in inspected branch heads; project artifacts remain to inspect.
News, macro, chart integration and runtime acceptance remain open.
