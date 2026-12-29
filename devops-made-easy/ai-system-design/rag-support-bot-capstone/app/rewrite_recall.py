"""rewrite_recall.py: does rewriting the message help retrieval? recall@1 and recall@3 on the app's
chunks table for the original text, the router's rewritten query, and both joined into one query.

Usage: python rewrite_recall.py MODEL [MODEL ...]
It reads the rewrites route_eval.py saved in results/ for routes.json (its 20 search messages,
which carry evidence) and for questions.json (the 40 lab questions)."""
import json, sys
from lab import connect, embed, search

sets = {"routes.json": [it for it in json.load(open("routes.json")) if "evidence" in it],
        "questions.json": [dict(q, query=q["question"]) for q in json.load(open("questions.json"))]}


def recall(conn, items, texts):
    found, ranks = {1: 0, 3: 0}, []
    for it, v in zip(items, embed(texts, "query")):
        hits = search(conn, "chunks", v, 3)
        rank = next((i for i, h in enumerate(hits, 1) if it["evidence"] in h["text"]), None)
        ranks.append(rank)
        for k in found:
            found[k] += bool(rank) and rank <= k
    return found, ranks


print(f"{'set':<16}{'model':<15}{'text':<10}{'recall@1':>9}{'recall@3':>9}  changed at k=3")
with connect() as conn:
    for set_name, items in sets.items():
        base, base_ranks = recall(conn, items, [it["query"] for it in items])
        n = len(items)
        print(f"{set_name:<16}{'-':<15}{'original':<10}{base[1] / n:>9.2f}{base[3] / n:>9.2f}")
        for model in sys.argv[1:]:
            saved = json.load(open(f"results/{model.replace(':', '-')}-{set_name.split('.')[0]}.json"))
            rewrites = [saved[it["id"]]["query"] for it in items]
            for label, texts in (("rewrite", rewrites), ("both", [f"{it['query']} {r}" for it, r in zip(items, rewrites)])):
                found, ranks = recall(conn, items, texts)
                won = [it["id"] for it, a, b in zip(items, base_ranks, ranks) if not a and b]
                lost = [it["id"] for it, a, b in zip(items, base_ranks, ranks) if a and not b]
                print(f"{'':<16}{model:<15}{label:<10}{found[1] / n:>9.2f}{found[3] / n:>9.2f}  "
                      f"found {' '.join(won) or '-'}, lost {' '.join(lost) or '-'}")
