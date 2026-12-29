"""sweep.py: replay traffic.json through an empty cache at several thresholds, without calling the
chat model, and count hits. A hit is wrong when the stored question had a different intent.
Each threshold runs twice: on distance alone, then with the numbers-and-weekdays guard."""
import json
import semcache
from lab import embed

traffic = json.load(open("traffic.json"))
vectors = embed([t["question"] for t in traffic], "query")


def replay(threshold, guard):
    semcache.reset()
    hits, wrong = 0, []
    for t, v in zip(traffic, vectors):
        hit = semcache.lookup(v, threshold, t["question"] if guard else None)
        if hit:
            hits += 1
            if hit["intent"] != t["intent"]:
                wrong.append(f"{t['intent']}->{hit['intent']}")
        else:
            semcache.store(v, t["question"], "", t["intent"])
    return hits, wrong


print(f"{len(traffic)} requests, {len({t['intent'] for t in traffic})} different intents")
print(f"{'threshold':>9}{'hits':>6}{'wrong':>7}{'guarded hits':>14}{'wrong':>7}  wrong hits without the guard")
for threshold in (0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.20):
    hits, wrong = replay(threshold, False)
    ghits, gwrong = replay(threshold, True)
    print(f"{threshold:>9.2f}{hits:>6}{len(wrong):>7}{ghits:>14}{len(gwrong):>7}  {' '.join(wrong)}")
