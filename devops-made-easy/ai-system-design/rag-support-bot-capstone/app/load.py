"""load.py: send questions to the ask API from C users at once and report latency and tokens.

Usage: python load.py CONCURRENCY REQUESTS [--keep-cache] [--no-warm-up]
Each user sends its next question as soon as its previous answer arrives.
Before the clock starts it unloads the chat model, which empties Ollama's prompt cache, then sends
one warm-up question so the model is loaded again. The flags skip those two steps.
"""
import asyncio, json, sys, time
import httpx
from lab import OLLAMA, CHAT_MODEL

concurrency, total = int(sys.argv[1]), int(sys.argv[2])
questions = [q["question"] for q in json.load(open("questions.json"))]
results = []


async def user(api, queue):
    while not queue.empty():
        question = questions[await queue.get() % len(questions)]
        start = time.perf_counter()
        r = await api.post("/ask", json={"question": question})
        body = r.json()
        results.append((r.status_code, time.perf_counter() - start,
                        body.get("tokens", {}).get("input", 0), body.get("tokens", {}).get("output", 0)))


async def main():
    for _ in range(30):  # after a restart, wait up to 30 s for the API to answer
        try:
            httpx.get("http://localhost:8000/healthz")
            break
        except httpx.TransportError:
            time.sleep(1)
    if "--keep-cache" not in sys.argv:
        httpx.post(f"{OLLAMA}/api/generate", json={"model": CHAT_MODEL, "keep_alive": 0}, timeout=60)
        while any(m["name"] == CHAT_MODEL for m in httpx.get(f"{OLLAMA}/api/ps").json()["models"]):
            time.sleep(0.5)
    if "--no-warm-up" not in sys.argv:
        httpx.post("http://localhost:8000/ask", json={"question": "Which runbooks are there?"}, timeout=300)
    queue = asyncio.Queue()
    for i in range(total):
        queue.put_nowait(i)
    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=300) as api:
        start = time.perf_counter()
        await asyncio.gather(*(user(api, queue) for _ in range(concurrency)))
        return time.perf_counter() - start


wall = asyncio.run(main())
ok = sorted(s for code, s, _, _ in results if code == 200)
codes = {}
for code, *_ in results:
    codes[code] = codes.get(code, 0) + 1
pct = lambda p: ok[min(len(ok) - 1, round(p / 100 * (len(ok) - 1)))]
tin = sum(r[2] for r in results if r[0] == 200) / max(len(ok), 1)
tout = sum(r[3] for r in results if r[0] == 200) / max(len(ok), 1)
print(f"users {concurrency}  requests {total}  status {codes}  {len(ok) / wall:.2f} answers/s")
if ok:
    print(f"latency p50 {pct(50):.1f} s  p95 {pct(95):.1f} s  max {ok[-1]:.1f} s"
          f"  tokens per answer {tin:.0f} in + {tout:.0f} out")
