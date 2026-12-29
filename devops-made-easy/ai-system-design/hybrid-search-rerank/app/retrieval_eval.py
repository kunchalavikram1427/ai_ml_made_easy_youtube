"""retrieval_eval.py: recall@1, @3 and @5 and MRR at each stage of hybrid retrieval, and the time
each stage takes per question (p50 and p95).

Usage: python retrieval_eval.py [--weights V,K] [--candidates N] [--mode or|and] [--no-rerank]
                                [--misses STAGE] [--show ID]
Questions: the 40 in questions.json (mostly paraphrases) and the 10 in questions-kw.json (exact strings).
A question is found at rank r when the r-th chunk is the first to contain its evidence text.
"total" is the time of the whole hybrid path for one question: embed, both searches, fuse and re-rank.
MRR is the mean of 1/r over the questions (0 when no chunk in the top 20 has it).
--weights V,K   fusion weights for the vector and keyword lists (default 1,1)
--candidates N  how many hits the cross-encoder re-scores, from the vector list and from the fused list (default 10)
--misses STAGE  list the questions that stage misses at k=3; --show ID prints each stage's top 5 for one question"""
import json, sys, time
import httpx
from lab import connect, embed
from hybrid import RERANK_URL, fuse, keyword, rerank, vector


def opt(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


weights = [float(w) for w in opt("--weights", "1,1").split(",")]
n, mode = int(opt("--candidates", "10")), opt("--mode", "or")
sets = {"paraphrase": json.load(open("questions.json")), "keyword": json.load(open("questions-kw.json"))}
questions = [dict(q, set=name) for name, qs in sets.items() for q in qs]
stages = ["vector", "keyword", "hybrid"] + ([] if "--no-rerank" in sys.argv else ["vector+rerank", "hybrid+rerank"])
if "--no-rerank" not in sys.argv:
    for _ in range(60):  # wait for the re-ranker to load its model
        try:
            httpx.get(RERANK_URL, timeout=2)
            break
        except httpx.TransportError:
            time.sleep(1)
    rerank("warm up", [{"text": "warm up"}], 1)

ms = {s: [] for s in ["embed", "vector search", "keyword search", "fuse", f"re-rank top {n}", "total"]}
ranks, shown = {s: {} for s in stages}, {}


def timed(name, fn, *args):
    start = time.perf_counter()
    out = fn(*args)
    ms[name].append((time.perf_counter() - start) * 1000)
    return out


with connect() as conn:
    for q in questions:
        v = timed("embed", lambda t: embed([t], "query")[0], q["question"])
        lists = {"vector": timed("vector search", vector, conn, v, 20),
                 "keyword": timed("keyword search", keyword, conn, q["question"], 20, mode)}
        lists["hybrid"] = timed("fuse", fuse, [lists["vector"], lists["keyword"]], weights)[:20]
        if len(stages) > 3:
            lists["vector+rerank"] = rerank(q["question"], lists["vector"], n)
            lists["hybrid+rerank"] = timed(f"re-rank top {n}", rerank, q["question"], lists["hybrid"], n)
        ms["total"].append(sum(ms[s][-1] for s in ms if s != "total" and len(ms[s]) == len(ms["embed"])))
        for s in stages:
            ranks[s][q["id"]] = next((i for i, h in enumerate(lists[s], 1) if q["evidence"] in h["text"]), None)
        if q["id"] == opt("--show", ""):
            shown = lists


def scores(stage, ids):
    r = [ranks[stage][i] for i in ids]
    return [sum(bool(x) and x <= k for x in r) / len(r) for k in (1, 3, 5)] + [sum(1 / x for x in r if x) / len(r)]


print(f"{len(questions)} questions: {len(sets['paraphrase'])} paraphrases, {len(sets['keyword'])} keyword-heavy; "
      f"keyword mode {mode}, fusion weights {opt('--weights', '1,1')}")
print(f"{'stage':<16}{'questions':<12}{'recall@1':>9}{'recall@3':>9}{'recall@5':>9}{'MRR':>7}")
for s in stages:
    for label, ids in (("all 50", [q["id"] for q in questions]),
                       ("paraphrase", [q["id"] for q in sets["paraphrase"]]), ("keyword", [q["id"] for q in sets["keyword"]])):
        print(f"{s if label == 'all 50' else '':<16}{label:<12}" + "".join(f"{x:>9.2f}" for x in scores(s, ids)[:3]) + f"{scores(s, ids)[3]:>7.2f}")


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, round(p / 100 * (len(values) - 1)))]


print(f"\n{'time per question':<20}{'p50 ms':>8}{'p95 ms':>8}")
for name, values in ms.items():
    if values:
        print(f"{name:<20}{pct(values, 50):>8.1f}{pct(values, 95):>8.1f}")
if "--misses" in sys.argv:
    stage = opt("--misses", "keyword")
    stage = next(s for s in stages if s.startswith(stage))
    print(f"\nmissed at k=3 by {stage}:")
    for q in questions:
        if not ranks[stage][q["id"]] or ranks[stage][q["id"]] > 3:
            print(f"  {q['id']} rank {ranks[stage][q['id']] or '-'}: {q['question']}")
if shown:
    q = next(q for q in questions if q["id"] == opt("--show", ""))
    print(f"\n{q['id']}: {q['question']}  (wanted {q['source']})")
    for s in stages:
        print(f"  {s}: " + ", ".join(f"{i}. {h['source']} {h['score']}" for i, h in enumerate(shown[s][:5], 1)))
