"""check_eval.py: score the grounding checks on planted answers.

Usage: python check_eval.py [--grader PROMPT]   the grader's prompt, default prompts/grade.txt
       python check_eval.py --show ID [ID ...]   print the last run's results for those questions
planted.json holds 20 questions, each with a correct answer and a wrong one (a changed port, team,
channel, number of hours or days, flag, command, or a flipped instruction), and the chunk each
answer cites. Every answer goes through the code check (as written, and with number words
normalised) and the model grader. A flag on a wrong answer is a catch; a flag on a correct answer
is a false alarm. The chat model is unloaded first, so the grader starts from an empty cache.
"""
import json, pathlib, statistics, sys, time
from grounding import chunk_text, code_check, grade
from lab import CHAT_MODEL, client

items = json.load(open("planted.json"))
saved = pathlib.Path("results/checks.json")

if "--show" in sys.argv:
    ids = sys.argv[sys.argv.index("--show") + 1:]
    for r in json.load(open(saved)):
        if r["id"] in ids:
            print(f"{r['id']} {r['label']:7} {r['answer']}\n  code: {r['code'] or 'pass'}   normalised: "
                  f"{r['norm'] or 'pass'}\n  grader: {'pass' if r['grader'] else 'FLAG'} ({r['reason']})")
    sys.exit()

prompt = sys.argv[sys.argv.index("--grader") + 1] if "--grader" in sys.argv else "prompts/grade.txt"
print(f"grader prompt: {prompt}")
client.post("/api/generate", json={"model": CHAT_MODEL, "keep_alive": 0})
while any(m["name"] == CHAT_MODEL for m in client.get("/api/ps").json()["models"]):
    time.sleep(0.5)
rows = []
for p in items:
    chunks = chunk_text([p["cites"]])
    for label in ("correct", "wrong"):
        start = time.perf_counter()
        code = code_check(p[label], chunks)
        code_ms = (time.perf_counter() - start) * 1000
        ok, reason, ms = grade(p["question"], p[label], chunks, prompt)
        rows.append({"id": p["id"], "label": label, "answer": p[label], "code": code,
                     "norm": code_check(p[label], chunks, normalise=True),
                     "code_ms": code_ms, "grader": ok, "reason": reason, "grader_ms": ms})
pathlib.Path("results").mkdir(exist_ok=True)
json.dump(rows, open(saved, "w"), indent=1)
rows[0]["grader_ms"] = None  # the first grade also loaded the model: leave it out of the timing

checks = {
    "code": lambda r: bool(r["code"]),
    "code, normalised": lambda r: bool(r["norm"]),
    "grader": lambda r: not r["grader"],
    "normalised or grader": lambda r: bool(r["norm"]) or not r["grader"],
    "normalised and grader": lambda r: bool(r["norm"]) and not r["grader"],
}
wrong = [r for r in rows if r["label"] == "wrong"]
right = [r for r in rows if r["label"] == "correct"]
print(f"{'check':22} {'caught':>7} {'false alarms':>13}  missed (wrong answers that passed)   false alarms on")
for name, flags in checks.items():
    missed = [r["id"] for r in wrong if not flags(r)]
    alarms = [r["id"] for r in right if flags(r)]
    print(f"{name:22} {len(wrong) - len(missed):>3}/{len(wrong)} {len(alarms):>8}/{len(right)}    "
          f"{' '.join(missed) or '-':36} {' '.join(alarms) or '-'}")
code_ms = sorted(r["code_ms"] for r in rows)
grader_ms = sorted(r["grader_ms"] for r in rows if r["grader_ms"])
print(f"time per answer: code check p50 {statistics.median(code_ms):.2f} ms, max {code_ms[-1]:.2f} ms; "
      f"grader p50 {statistics.median(grader_ms):.0f} ms, p95 {grader_ms[int(0.95 * (len(grader_ms) - 1))]} ms")
