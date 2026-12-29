"""stages.py: read the last N traces of ask-api from Jaeger and print p50 and p95 per stage."""
import datetime as dt, statistics, sys
import httpx

n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
now = dt.datetime.now(dt.timezone.utc)
params = {"query.service_name": "ask-api", "query.num_traces": n,
          "query.start_time_min": (now - dt.timedelta(hours=1)).isoformat(), "query.start_time_max": now.isoformat()}
data = httpx.get("http://jaeger:16686/api/v3/traces", params=params, timeout=30).json()
stages, tokens = {}, {"input": [], "output": []}
for rs in data["result"]["resourceSpans"]:
    for ss in rs["scopeSpans"]:
        for s in ss["spans"]:
            ms = (int(s["endTimeUnixNano"]) - int(s["startTimeUnixNano"])) / 1e6
            stages.setdefault(s["name"], []).append(ms)
            attrs = {a["key"]: a["value"] for a in s.get("attributes", [])}
            for kind in tokens:
                if f"gen_ai.usage.{kind}_tokens" in attrs:
                    tokens[kind].append(int(attrs[f"gen_ai.usage.{kind}_tokens"]["intValue"]))


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, round(p / 100 * (len(values) - 1)))]


print(f"{'stage':<26}{'spans':>6}{'p50 ms':>9}{'p95 ms':>9}")
for name in sorted(stages, key=lambda k: -statistics.median(stages[k])):
    v = stages[name]
    if name.startswith(("POST /ask http", "GET")):
        continue
    print(f"{name:<26}{len(v):>6}{pct(v, 50):>9.0f}{pct(v, 95):>9.0f}")
if tokens["input"]:
    print(f"tokens per request: input p50 {pct(tokens['input'], 50)}, output p50 {pct(tokens['output'], 50)}")
