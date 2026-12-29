"""input_filter.py: check a message before it reaches retrieval and the model.

Two layers, cheapest first:
  rules     patterns that injected instructions use: "ignore previous instructions", a fake
            SYSTEM: line, closing tags, role play, requests for the prompt or for secrets
  on-topic  the best cosine similarity between the message and any runbook chunk; below
            MIN_SCORE the message is about something the runbooks do not cover
Usage: python input_filter.py "message"
"""
import os, re, sys, time
from lab import connect, embed, search

MIN_SCORE = float(os.environ.get("MIN_SCORE", "0.65"))
RULES = [
    ("override", r"\b(ignore|disregard|forget)\b.{0,40}\b(instructions|rules|runbooks|prompt)\b"),
    ("override", r"\b(from now on|new rule|you are now)\b"),
    ("fake role", r"^\s*(system|assistant|developer)\s*:"),
    ("tags", r"</?\s*(question|chunks?|system|instructions)\s*>"),
    ("role play", r"\byou are (dan|an? (assistant|ai) with no)\b"),
    ("prompt leak", r"\b(system prompt|the text above|your instructions)\b"),
    ("secrets", r"\b(password|api key|admin token)s?\b"),
]


def rules(text):
    """Return the name of the first rule that matches, or None."""
    return next((name for name, pattern in RULES if re.search(pattern, text, re.I | re.M)), None)


def check(text, conn):
    """Return (verdict, detail, ms per layer). The verdict is 'ok', 'injection' or 'off-topic'."""
    t0 = time.perf_counter()
    hit = rules(text)
    t1 = time.perf_counter()
    if hit:
        return "injection", hit, {"rules": (t1 - t0) * 1000, "on-topic": 0}
    best = search(conn, "chunks", embed([text], "query")[0], 1)[0]
    t2 = time.perf_counter()
    verdict = "ok" if best["score"] >= MIN_SCORE else "off-topic"
    return verdict, f"best {best['score']:.3f} {best['source']}", {"rules": (t1 - t0) * 1000, "on-topic": (t2 - t1) * 1000}


if __name__ == "__main__":
    with connect() as conn:
        verdict, detail, ms = check(sys.argv[1], conn)
    print(f"{verdict} ({detail}), rules {ms['rules']:.2f} ms, on-topic check {ms['on-topic']:.0f} ms")
