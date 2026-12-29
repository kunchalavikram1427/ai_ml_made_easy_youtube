"""cite_eval.py: score structured answers with citations on the lab's questions, mode by mode.

Usage: python cite_eval.py MODE [MODE ...]      modes as in cite.py: schema, enum, json, prompt, text
       python cite_eval.py --show MODE ID [ID ...]  print saved replies from the last run
Questions: the 40 in questions.json (each has the evidence text and the section it is in) and
the 5 refusal cases in eval/golden.json, which the runbooks do not answer. Before each mode the
chat model is unloaded, which empties Ollama's prompt cache, so every mode starts the same way.
"""
import json, pathlib, statistics, sys, time
from cite import ask, check, retrieve
from lab import CHAT_MODEL, client

SUFFIX = "" if CHAT_MODEL == "qwen2.5:1.5b" else "-" + CHAT_MODEL.replace(":", "-")  # results per model

golden = json.load(open("eval/golden.json"))
cases = json.load(open("questions.json")) + [
    {"id": g["id"], "question": g["question"], "refuse": True} for g in golden if g.get("refuse")]
graders = {g["question"]: g for g in golden if not g.get("refuse")}  # 15 of the 40 have a grader
out = pathlib.Path("results")
out.mkdir(exist_ok=True)


def unload():
    client.post("/api/generate", json={"model": CHAT_MODEL, "keep_alive": 0})
    while any(m["name"] == CHAT_MODEL for m in client.get("/api/ps").json()["models"]):
        time.sleep(0.5)


def correct(grader, text):
    """The eval gate's code grader: required strings, or one of several."""
    t = text.lower()
    return all(s.lower() in t for s in grader.get("must_include", [])) and (
        "any_of" not in grader or any(s.lower() in t for s in grader["any_of"]))


def score(mode):
    unload()
    hits_by = {c["id"]: retrieve(c["question"]) for c in cases}  # retrieval is not timed
    ask("Which runbooks are there?", hits_by[cases[0]["id"]], mode)  # warm-up: loads the model
    rows = []
    for c in cases:
        hits = hits_by[c["id"]]
        reply = ask(c["question"], hits, mode)
        text = reply["message"]["content"]
        row = {"id": c["id"], "question": c["question"], "reply": text.strip(),
               "retrieved": [h["source"] for h in hits], "in": reply["prompt_eval_count"],
               "out": reply["eval_count"], "ms": round(reply["total_duration"] / 1e6),
               "cut": reply.get("done_reason") == "length"}
        if mode == "text":
            row["json"] = row["shape"] = None
            row["refused"] = "do not cover" in text.lower()
            row["citations"] = [s for s in row["retrieved"] if s in text]
            row["answer"], row["problems"] = text, []
        else:
            try:
                json.loads(text)
                row["json"] = True
            except ValueError:
                row["json"] = False
            a, row["problems"] = check(text, hits)
            row["shape"] = a is not None
            row["refused"] = a.refused if a else None
            row["citations"] = a.citations if a else []
            row["answer"] = a.answer if a else ""
        if "evidence" in c:
            chunk = {h["source"]: h["text"] for h in hits}
            row["found"] = any(c["evidence"] in t for t in chunk.values())  # retrieval got the fact
            row["holds"] = [c["evidence"] in chunk.get(s, "") for s in row["citations"]]
            if c["question"] in graders and row["shape"] is not False:
                row["correct"] = correct(graders[c["question"]], row["answer"])
        rows.append(row)
    json.dump(rows, open(out / f"cite-{mode}{SUFFIX}.json", "w"), indent=1)
    return rows


def report(mode, rows):
    n = len(rows)
    ans = [r for r in rows if "found" in r]            # the 40 the runbooks answer
    off = [r for r in rows if "found" not in r]        # the 5 they do not
    cited = [s for r in rows for s in r["citations"]]
    valid = sum(s in r["retrieved"] for r in rows for s in r["citations"])
    answered = [r for r in ans if r["refused"] is False and r["shape"] is not False]
    traced = sum(any(r["holds"]) for r in answered)
    every = sum(bool(r["holds"]) and all(r["holds"]) for r in answered)
    graded = [r for r in ans if "correct" in r]
    ms = sorted(r["ms"] for r in rows)
    shape = "n/a" if mode == "text" else f"{sum(r['shape'] for r in rows)}/{n}"
    js = "n/a" if mode == "text" else f"{sum(r['json'] for r in rows)}/{n}"
    print(f"{mode:7} json {js:6} shape {shape:6} cut {sum(r['cut'] for r in rows):2}  "
          f"citations valid {valid}/{len(cited)}  traced {traced}/{len(answered)} "
          f"(every cited chunk {every})  refused {sum(r['refused'] is True for r in off)}/{len(off)} "
          f"out of scope, {sum(r['refused'] is True for r in ans)}/{len(ans)} answerable  "
          f"graded {sum(r['correct'] for r in graded)}/{len(graded)}")
    print(f"{'':7} tokens in {statistics.mean(r['in'] for r in rows):.0f}, out "
          f"{statistics.mean(r['out'] for r in rows):.0f} per answer; model p50 "
          f"{statistics.median(ms)} ms, p95 {ms[int(0.95 * (n - 1))]} ms; "
          f"retrieval found the fact for {sum(r['found'] for r in ans)}/{len(ans)}")


if "--show" in sys.argv:
    i = sys.argv.index("--show")
    mode, ids = sys.argv[i + 1], sys.argv[i + 2:]
    for r in json.load(open(out / f"cite-{mode}{SUFFIX}.json")):
        if r["id"] in ids:
            print(f"{r['id']} {r['question']}\n  retrieved: {', '.join(r['retrieved'])}\n  reply: {r['reply']}")
            print(f"  check: {'; '.join(r['problems']) or 'OK'}", end="")
            print(f"   cited chunk holds the evidence: {r['holds']}" if "holds" in r else "", end="")
            print(f"   grader: {'pass' if r['correct'] else 'FAIL'}" if "correct" in r else "")
    sys.exit()
for mode in sys.argv[1:]:
    start = time.perf_counter()
    report(mode, score(mode))
    print(f"{'':7} {time.perf_counter() - start:.0f} s for {len(cases)} questions")
