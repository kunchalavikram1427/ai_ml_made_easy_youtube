"""noisy.py: a heavy user and a light user share the ask API for SECONDS. Print what each one got.

Usage: python noisy.py SECONDS
The heavy user runs 4 loops that ask again as soon as an answer arrives. The light user asks one
question, then waits 10 s. Both wait as long as Retry-After says when they get a 429 or a 503, then
ask the same question again, as a real client would. Like load.py, it first unloads the chat model
(which empties Ollama's prompt cache) and sends one warm-up question.
"""
import asyncio, json, sys, time
import httpx
from lab import OLLAMA, CHAT_MODEL

seconds = float(sys.argv[1])
questions = iter(q["question"] for q in json.load(open("questions.json")))  # each question once
results = {"heavy": [], "light": []}


async def user(api, name, pause, end):
    while time.perf_counter() < end:
        question = next(questions)
        while True:
            start = time.perf_counter()
            r = await api.post("/ask", json={"question": question, "user": name})
            results[name].append((r.status_code, time.perf_counter() - start))
            if r.status_code not in (429, 503):
                break
            await asyncio.sleep(float(r.headers.get("retry-after", "1")))
        await asyncio.sleep(pause)


async def main():
    for _ in range(30):  # after a restart, wait up to 30 s for the API to answer
        try:
            httpx.get("http://localhost:8000/healthz")
            break
        except httpx.TransportError:
            time.sleep(1)
    httpx.post(f"{OLLAMA}/api/generate", json={"model": CHAT_MODEL, "keep_alive": 0}, timeout=60)
    while any(m["name"] == CHAT_MODEL for m in httpx.get(f"{OLLAMA}/api/ps").json()["models"]):
        time.sleep(0.5)
    httpx.post("http://localhost:8000/ask", json={"question": "Which runbooks are there?", "user": "warm-up"}, timeout=300)
    end = time.perf_counter() + seconds
    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=300) as api:
        await asyncio.gather(*(user(api, "heavy", 0, end) for _ in range(4)), user(api, "light", 10, end))


asyncio.run(main())
for name, rs in results.items():
    ok = sorted(s for code, s in rs if code == 200)
    codes = {}
    for code, _ in rs:
        codes[code] = codes.get(code, 0) + 1
    pct = lambda p: ok[min(len(ok) - 1, round(p / 100 * (len(ok) - 1)))]
    line = f"{name:<6} {len(rs):>3} requests  status {codes}"
    print(line + (f"  answered: p50 {pct(50):.1f} s  p95 {pct(95):.1f} s" if ok else ""))
