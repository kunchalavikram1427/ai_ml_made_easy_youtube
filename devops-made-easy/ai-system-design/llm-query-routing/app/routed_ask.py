"""routed_ask.py: route a message first, then act on the route. Only "search" pays for the embedding,
the vector search and the answer model; the other routes reply at once.
Usage: python routed_ask.py "message" [--router MODEL]
The router uses the worked examples and the guard. Search embeds the original message (rewrite_recall.py
shows why), and the answer model sees the original message too."""
import os, pathlib, sys, time
from lab import chat, connect, embed, search
from router import guard, llm

REPLIES = {"refuse": "I can only answer questions about our runbooks.",
           "person": "This needs a person. Ask the on-call engineer in #incident-room.",
           "chat": "Hello. Ask me anything about the runbooks."}
PROMPT = pathlib.Path("prompts/answer.txt").read_text().strip()


def opt(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


message = sys.argv[1]
model = opt("--router", "qwen2.5:0.5b")
ms, t0 = {}, time.perf_counter()
routed = llm(message, model, examples="prompts/route-examples.json")
route = guard(message, routed["route"])
ms["route"] = round(routed["ms"])
if route == "search":
    start = time.perf_counter()
    vector = embed([message], "query")[0]
    ms["embed"] = round((time.perf_counter() - start) * 1000)
    start = time.perf_counter()
    with connect() as conn:
        hits = search(conn, "chunks", vector, int(os.environ.get("TOP_K", "3")))
    ms["retrieve"] = round((time.perf_counter() - start) * 1000)
    context = "\n\n".join(f"[{h['source']}]\n{h['text']}" for h in hits)
    start = time.perf_counter()
    reply = chat(PROMPT, f"Runbook sections:\n{context}\n\nQuestion: {message}",
                 int(os.environ.get("MAX_TOKENS", "120")), float(os.environ.get("TEMPERATURE", "0")))
    ms["generate"] = round((time.perf_counter() - start) * 1000)
    answer = reply["message"]["content"].strip()
else:
    hits, answer = [], REPLIES[route]
ms["total"] = round((time.perf_counter() - t0) * 1000)
print(f"route: {route}" + (f" (router said {routed['route']})" if route != routed["route"] else "") + f", by {model}")
print(f"rewrite: {routed['query']}")
if hits:
    print("retrieved: " + ", ".join(f"{h['source']} {h['score']}" for h in hits))
print("ms: " + ", ".join(f"{k} {v}" for k, v in ms.items()))
print(f"answer: {answer}")
