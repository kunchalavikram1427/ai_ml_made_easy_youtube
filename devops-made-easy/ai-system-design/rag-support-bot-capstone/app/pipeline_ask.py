"""pipeline_ask.py: ask the ask API one or more questions, in order, and print what each stage did."""
import sys, time
import httpx


def post(question):
    for _ in range(30):  # after a restart, wait up to 30 s for the API to listen
        try:
            return httpx.post("http://localhost:8000/ask", json={"question": question}, timeout=300)
        except httpx.ConnectError:
            time.sleep(1)
    raise SystemExit("the API is not listening")


for question in sys.argv[1:]:
    r = post(question)
    print(f"Q: {question}")
    if r.status_code != 200:
        print(f"  HTTP {r.status_code}: {r.text[:100]}")
        continue
    b = r.json()
    cache = "off" if b["cache"] is None else f"hit {b['cache']['distance']} ({b['cache']['question']})" if b["cache"]["hit"] else "miss"
    g = b["grounding"]
    print(f"  route {b['route']}  cache {cache if b['route'] == 'search' else '-'}  model {b['model'] or '-'}"
          f"  grounding {'-' if g is None else 'ok' if g['ok'] else 'BLOCKED ' + '; '.join(g['problems'] + g['missing'])}")
    if b.get("retrieved"):
        print(f"  retrieved {', '.join(b['retrieved'])}\n  cited {', '.join(b['citations']) or 'nothing'}")
    print("  ms " + ", ".join(f"{k} {v}" for k, v in b["ms"].items()))
    print("  tokens " + (", ".join(f"{k} {v}" for k, v in b["calls"].items()) or "none"))
    print(f"  answer: {b['answer']}")
