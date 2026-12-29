"""traffic.py: send the first N questions from questions.json to the ask API, one at a time."""
import json, sys
import httpx

n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
questions = json.load(open("questions.json"))[:n]
with httpx.Client(base_url="http://localhost:8000", timeout=120) as api:
    for q in questions:
        r = api.post("/ask", json={"question": q["question"]})
        body = r.json()
        if r.status_code != 200:
            print(f"{q['id']} HTTP {r.status_code} {body}")
            continue
        t = body["ms"]
        print(f"{q['id']} {t['total']:>6} ms  embed {t['embed']:>5}  retrieve {t['retrieve']:>3}  generate {t['generate']:>6}"
              f"  tokens {body['tokens']['input']}+{body['tokens']['output']}")
