"""pipeline_load.py: send a set of questions to the ask API from USERS users at once and report
latency, tokens and what each stage did, against the budget from the budget guide.

Usage: python pipeline_load.py USERS [--set FILE]   (FILE defaults to traffic.json)
It runs fresh.py first, so every run starts the same: models loaded, nothing in Ollama's prompt
cache or the semantic cache. Each user sends its next question as soon as its previous answer arrives."""
import asyncio, json, subprocess, sys, time
import httpx
from lab import CHAT_MODEL

BUDGET_S, BUDGET_TOKENS = 8, 400  # p95 under 8 s, at most 400 tokens per answer
users = int(sys.argv[1])
items = json.load(open(sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "traffic.json"))
results = []


async def user(api, queue):
    while not queue.empty():
        question = items[await queue.get()]["question"]
        start = time.perf_counter()
        r = await api.post("/ask", json={"question": question})
        results.append((r.status_code, time.perf_counter() - start, dict(r.json(), question=question)))


async def main():
    queue = asyncio.Queue()
    for i in range(len(items)):
        queue.put_nowait(i)
    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=300) as api:
        start = time.perf_counter()
        await asyncio.gather(*(user(api, queue) for _ in range(users)))
        return time.perf_counter() - start


for _ in range(30):  # after a restart, wait up to 30 s for the API to answer
    try:
        httpx.get("http://localhost:8000/healthz")
        break
    except httpx.TransportError:
        time.sleep(1)
subprocess.run([sys.executable, "fresh.py"], check=True)
wall = asyncio.run(main())
ok = [(s, b) for code, s, b in results if code == 200]
lat = sorted(s for s, _ in ok)
codes = {}
for code, *_ in results:
    codes[code] = codes.get(code, 0) + 1
pct = lambda v, p: v[min(len(v) - 1, round(p / 100 * (len(v) - 1)))]
answered = [b["tokens"]["input"] + b["tokens"]["output"] for _, b in ok if b["tokens"]["input"]]
every = [sum(b["calls"].values()) for _, b in ok]
count = lambda test: sum(1 for _, b in ok if test(b))
print(f"users {users}  requests {len(items)}  status {codes}  {len(ok) / wall:.2f} answers/s")
if lat:
    print(f"latency p50 {pct(lat, 50):.1f} s  p95 {pct(lat, 95):.1f} s  max {lat[-1]:.1f} s")
    print(f"tokens per model answer {sum(answered) / max(len(answered), 1):.0f} (max {max(answered, default=0)}), "
          f"all model calls per request {sum(every) / len(every):.0f}")
    print(f"routed away {count(lambda b: b['route'] != 'search')}, cache hits {count(lambda b: (b['cache'] or {}).get('hit'))}, "
          f"fallbacks {count(lambda b: b['model'] and b['model'] != CHAT_MODEL)}, "
          f"grounding flags {count(lambda b: b['grounding'] and not b['grounding']['ok'])}, of {len(ok)} answered")
    for _, b in ok:  # the requests a stage changed, one line each
        g = b["grounding"] or {"ok": True}
        if b["route"] != "search" or not g["ok"] or (b["model"] and b["model"] != CHAT_MODEL):
            why = (f"routed to {b['route']}" if b["route"] != "search" else f"fallback {b['model']}" if b["model"] != CHAT_MODEL
                   else f"grounding: {'; '.join(g['problems']) or 'not in the chunks: ' + ', '.join(g['missing'])}")
            print(f"  {why}: {b['question']}")
    kept = len(ok) == len(items) and pct(lat, 95) < BUDGET_S and max(answered, default=0) <= BUDGET_TOKENS
    print(f"budget (p95 under {BUDGET_S} s, every answer within {BUDGET_TOKENS} tokens, no errors): {'kept' if kept else 'BROKEN'}")
