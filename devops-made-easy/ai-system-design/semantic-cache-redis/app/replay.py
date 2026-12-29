"""replay.py: send traffic.json through the semantic cache in front of the ask API, for real.
Usage: python replay.py THRESHOLD [--no-guard]"""
import json, sys, time
import httpx
import semcache
from lab import embed

threshold, guard = float(sys.argv[1]), "--no-guard" not in sys.argv
traffic = json.load(open("traffic.json"))
api = httpx.Client(base_url="http://localhost:8000", timeout=120)
semcache.reset()
times, spent, saved, wrong = {"hit": [], "miss": []}, 0, 0, []
for t in traffic:
    start = time.perf_counter()
    vector = embed([t["question"]], "query")[0]
    hit = semcache.lookup(vector, threshold, t["question"] if guard else None)
    if hit:
        times["hit"].append(time.perf_counter() - start)
        saved += int(hit["tokens"])
        label = "HIT  "
        if hit["intent"] != t["intent"]:
            wrong.append(t["question"])
            label = "WRONG"
        print(f"{label} {hit['distance']:.3f}  {t['question']}\n       reused: {hit['question']} -> {hit['answer']}")
        continue
    body = api.post("/ask", json={"question": t["question"]}).json()
    tokens = body["tokens"]["input"] + body["tokens"]["output"]
    semcache.store(vector, t["question"], body["answer"], t["intent"], tokens=tokens)
    times["miss"].append(time.perf_counter() - start)
    spent += tokens


def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, round(p / 100 * (len(v) - 1)))] * 1000


print(f"\n{len(traffic)} requests, threshold {threshold}, guard {'on' if guard else 'off'}")
print(f"hits {len(times['hit'])} ({len(times['hit']) / len(traffic):.0%}), wrong hits {len(wrong)}")
for kind, v in times.items():
    print(f"{kind:<5} p50 {pct(v, 50):>6.0f} ms   p95 {pct(v, 95):>6.0f} ms")
print(f"model tokens spent {spent}, avoided by hits {saved} ({saved / (spent + saved):.0%})")
