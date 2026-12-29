"""cached_ask.py: ask one question through the semantic cache, without resetting it.
Usage: python cached_ask.py "QUESTION" [--version V]   (threshold 0.15, guard on)"""
import sys, time
import httpx
import semcache
from lab import embed

question = sys.argv[1]
version = sys.argv[sys.argv.index("--version") + 1] if "--version" in sys.argv else "v1"
start = time.perf_counter()
vector = embed([question], "query")[0]
hit = semcache.lookup(vector, 0.15, question, version)
if hit:
    print(f"HIT {hit['distance']:.3f} ({hit['question']}) {(time.perf_counter() - start) * 1000:.0f} ms")
    print(hit["answer"])
else:
    body = httpx.post("http://localhost:8000/ask", json={"question": question}, timeout=120).json()
    tokens = body["tokens"]["input"] + body["tokens"]["output"]
    semcache.store(vector, question, body["answer"], version=version, tokens=tokens)
    print(f"MISS {(time.perf_counter() - start) * 1000:.0f} ms")
    print(body["answer"])
