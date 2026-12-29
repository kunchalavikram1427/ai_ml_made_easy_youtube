"""fallback_rate.py: read the last N ask-api requests from Jaeger and alert when too many fell back.

Usage: python fallback_rate.py [N] [--max RATE]
A request fell back when one of its chat spans has app.fallback = true, whatever the fallback
answered. Exit code 1 is the alert.
"""
import datetime as dt, sys, time
import httpx

time.sleep(6)  # the app sends spans in batches every 5 s, so wait for the last request's spans

n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 20
limit = float(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 0.1
now = dt.datetime.now(dt.timezone.utc)
params = {"query.service_name": "ask-api", "query.num_traces": n,
          "query.start_time_min": (now - dt.timedelta(hours=1)).isoformat(), "query.start_time_max": now.isoformat()}
data = httpx.get("http://jaeger:16686/api/v3/traces", params=params, timeout=30).json()
requests = {}  # trace ID -> [HTTP status, fell back?]
for rs in data["result"]["resourceSpans"]:
    for ss in rs["scopeSpans"]:
        for s in ss["spans"]:
            attrs = {a["key"]: list(a["value"].values())[0] for a in s.get("attributes", [])}
            r = requests.setdefault(s["traceId"], [None, False])
            if s["name"] == "POST /ask":
                r[0] = str(attrs.get("http.status_code"))
            if attrs.get("app.fallback") is True:
                r[1] = True
asks = [r for r in requests.values() if r[0]]
fell = sum(r[1] for r in asks)
rate = fell / max(len(asks), 1)
codes = {}
for status, _ in asks:
    codes[status] = codes.get(status, 0) + 1
print(f"{len(asks)} requests, status {codes}, {fell} sent to the fallback model")
if rate > limit:
    print(f"ALERT: fallback rate {rate:.0%} is above {limit:.0%}")
    sys.exit(1)
print(f"OK: fallback rate {rate:.0%} is within {limit:.0%}")
