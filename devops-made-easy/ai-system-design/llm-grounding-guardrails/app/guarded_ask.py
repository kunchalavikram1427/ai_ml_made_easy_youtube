"""guarded_ask.py: answer a question with every check in front of the user.

input filter -> retrieve -> structured answer -> reply check -> code check -> model grader
Any check that fails replaces the answer with a fixed reply and says which check stopped it.
A refusal is replaced by the fixed refusal text, so the model's own words never skip the checks.
Usage: python guarded_ask.py "question" [--no-grader]
"""
import sys, time
from cite import ask, check, retrieve
from grounding import code_check, grade
from input_filter import check as filter_input
from lab import connect

FALLBACK = "I can't give a checked answer to that. Please look at the runbooks or ask in #incident-room."
REFUSAL = "The runbooks do not cover this."


def stage(name, ok, detail, start):
    print(f"{name:15} {'pass' if ok else 'BLOCK':5} {(time.perf_counter() - start) * 1000:6.0f} ms  {detail}")
    return ok


def guarded(question, use_grader=True):
    t = time.perf_counter()
    with connect() as conn:
        verdict, detail, _ = filter_input(question, conn)
    if not stage("input filter", verdict == "ok", f"{verdict}: {detail}", t):
        return FALLBACK
    t = time.perf_counter()
    hits = retrieve(question)
    print(f"{'retrieve':15} {'':5} {(time.perf_counter() - t) * 1000:6.0f} ms  {', '.join(h['source'] for h in hits)}")
    t = time.perf_counter()
    reply = ask(question, hits)
    print(f"{'model':15} {'':5} {(time.perf_counter() - t) * 1000:6.0f} ms  {reply['message']['content'].strip()}")
    t = time.perf_counter()
    answer, problems = check(reply["message"]["content"], hits)
    if not stage("reply check", not problems, "; ".join(problems) or "parses, and every cited chunk was retrieved", t):
        return FALLBACK
    if answer.refused:
        return REFUSAL
    chunks = {h["source"]: h["text"] for h in hits if h["source"] in answer.citations}
    t = time.perf_counter()
    missing = code_check(answer.answer, chunks, normalise=True)
    if not stage("code check", not missing, f"not in the cited chunks: {missing}" if missing else
                 "every number and name it found is in a cited chunk", t):
        return FALLBACK
    if use_grader:
        t = time.perf_counter()
        ok, reason, _ = grade(question, answer.answer, chunks, "prompts/grade-v2.txt")
        if not stage("grader", ok, reason, t):
            return FALLBACK
    return answer.answer


if __name__ == "__main__":
    print("to the user:", guarded(sys.argv[1], "--no-grader" not in sys.argv))
