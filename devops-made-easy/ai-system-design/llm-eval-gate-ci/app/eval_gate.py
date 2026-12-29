"""eval_gate.py: grade the ask API on eval/golden.json and fail (exit 1) on a regression.

Usage: python eval_gate.py [--save-baseline] [--runs N] [--keep-cache]
Each run first unloads the chat model, which empties Ollama's prompt cache, so every run starts
from the same state, as on a fresh CI runner. --keep-cache skips that.
The gate fails when the pass rate drops below the baseline's, or when a critical case that
passed in the baseline fails now. Cases that failed in the baseline too are listed, not blocked.
With --runs N it repeats the whole set N times and gates on the lowest pass rate.
"""
import json, sys, time
import httpx
from lab import OLLAMA, CHAT_MODEL

REFUSAL = "do not cover"
cases = json.load(open("eval/golden.json"))
api = httpx.Client(base_url="http://localhost:8000", timeout=120)
for _ in range(30):  # after a restart, wait up to 30 s for the API to answer
    try:
        api.get("/healthz")
        break
    except httpx.TransportError:
        time.sleep(1)
runs = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 1


def fresh_model():
    """Unload the chat model and wait until it is gone. Its prompt cache goes with it."""
    httpx.post(f"{OLLAMA}/api/generate", json={"model": CHAT_MODEL, "keep_alive": 0}, timeout=60)
    while any(m["name"] == CHAT_MODEL for m in httpx.get(f"{OLLAMA}/api/ps").json()["models"]):
        time.sleep(0.5)


def grade(case, answer):
    """Return None for a pass, or the reason for a fail. Every check is plain code: no model grades."""
    text = answer.lower()
    if case.get("refuse"):
        return None if REFUSAL in text else "should have said the runbooks do not cover this"
    if REFUSAL in text:
        return "refused a question the runbooks answer"
    missing = [s for s in case.get("must_include", []) if s.lower() not in text]
    if missing:
        return f"missing {missing}"
    if "any_of" in case and not any(s.lower() in text for s in case["any_of"]):
        return f"none of {case['any_of']}"
    return None


def run_once():
    if "--keep-cache" not in sys.argv:
        fresh_model()
    results, tokens, start = {}, 0, time.perf_counter()
    for case in cases:
        body = api.post("/ask", json={"question": case["question"]}).json()
        tokens += body["tokens"]["input"] + body["tokens"]["output"]
        results[case["id"]] = grade(case, body["answer"])
        if results[case["id"]]:
            print(f"FAIL {case['id']} {results[case['id']]}\n     answer: {body['answer'][:150]}")
    passed = sum(r is None for r in results.values())
    print(f"passed {passed}/{len(cases)} in {time.perf_counter() - start:.0f} s, {tokens} model tokens")
    return results, passed / len(cases)


all_runs = [run_once() for _ in range(runs)]
results, rate = min(all_runs, key=lambda r: r[1])
if runs > 1:
    print(f"pass rates over {runs} runs: {' '.join(f'{r:.2f}' for _, r in all_runs)}")
if "--save-baseline" in sys.argv:
    json.dump({"pass_rate": rate, "results": {k: v is None for k, v in results.items()}},
              open("eval/baseline.json", "w"), indent=1)
    print(f"baseline saved: pass rate {rate:.2f}")
    sys.exit(0)
baseline = json.load(open("eval/baseline.json"))
problems = [f"pass rate {rate:.2f} is below the baseline {baseline['pass_rate']:.2f}"] if rate < baseline["pass_rate"] else []
newly = [k for k, ok in baseline["results"].items() if ok and results.get(k)]
known = [k for k, ok in baseline["results"].items() if not ok and results.get(k)]
problems += [f"critical case {c['id']} failed" for c in cases if c.get("critical") and c["id"] in newly]
print(f"newly failing: {' '.join(newly) or 'none'}   still failing from the baseline: {' '.join(known) or 'none'}")
print("GATE FAILED: " + "; ".join(problems) if problems else f"GATE PASSED: pass rate {rate:.2f}, baseline {baseline['pass_rate']:.2f}")
sys.exit(1 if problems else 0)
