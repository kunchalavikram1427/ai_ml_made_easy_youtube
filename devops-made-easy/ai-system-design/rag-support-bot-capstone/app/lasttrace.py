"""lasttrace.py: print the spans of the newest ask-api trace in Jaeger, with their timings and GenAI attributes."""
import datetime as dt
import httpx

now = dt.datetime.now(dt.timezone.utc)
params = {"query.service_name": "ask-api", "query.num_traces": 1,
          "query.start_time_min": (now - dt.timedelta(hours=1)).isoformat(), "query.start_time_max": now.isoformat()}
data = httpx.get("http://jaeger:16686/api/v3/traces", params=params, timeout=30).json()
spans = [s for rs in data["result"]["resourceSpans"] for ss in rs["scopeSpans"] for s in ss["spans"]]
spans = [s for s in spans if not s["name"].startswith("POST /ask http")]
start = min(int(s["startTimeUnixNano"]) for s in spans)
for s in sorted(spans, key=lambda s: int(s["startTimeUnixNano"])):
    at = (int(s["startTimeUnixNano"]) - start) / 1e6
    took = (int(s["endTimeUnixNano"]) - int(s["startTimeUnixNano"])) / 1e6
    print(f"{s['name']:<28} starts at {at:>6.0f} ms, takes {took:>6.0f} ms")
    for a in s.get("attributes", []):
        if a["key"].startswith(("gen_ai.", "ollama.", "error.", "http.response.status_code")):
            print(f"    {a['key']} = {list(a['value'].values())[0]}")
    if s.get("status", {}).get("code") == 2:
        print(f"    status = ERROR {s['status'].get('message', '')[:70]}")
