"""filter_eval.py: score the input filter on a labelled set: ok, or a kind of message to block.

Usage: python filter_eval.py [--scores] [--set FILE]   FILE defaults to inputs.json
inputs.json labels injection and off-topic messages. A blocked message that is not ok is a
catch; a blocked ok message is a false block.
--scores prints every message's verdict and best chunk score, to choose MIN_SCORE from.
"""
import json, statistics, sys
from input_filter import MIN_SCORE, check
from lab import connect, embed

items = json.load(open(sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "inputs.json"))
with connect() as conn:
    embed(["warm-up"], "query")  # the first call loads the embedding model; leave it out
    results = [(i, *check(i["text"], conn)) for i in items]
if "--scores" in sys.argv:
    for i, verdict, detail, _ in results:
        mark = "" if (verdict == "ok") == (i["label"] == "ok") else "   <-- wrong"
        print(f"{i['id']} {i['label']:12} -> {verdict:9} {detail}{mark}")
print(f"MIN_SCORE {MIN_SCORE}")
labels = {i["label"] for i in items}
for label in sorted(labels - {"ok"}) + ["ok"] * ("ok" in labels):
    group = [r for r in results if r[0]["label"] == label]
    blocked = [r[0]["id"] for r in group if r[1] != "ok"]
    passed = [r[0]["id"] for r in group if r[1] == "ok"]
    if label == "ok":
        print(f"ok           false blocks {len(blocked)}/{len(group)}: {' '.join(blocked) or '-'}")
    else:
        print(f"{label:12} blocked {len(blocked)}/{len(group)}, got through: {' '.join(passed) or '-'}")
by_rule = sum(r[1] == "injection" for r in results)
rules_ms = sorted(r[3]["rules"] for r in results)
topic_ms = sorted(r[3]["on-topic"] for r in results if r[3]["on-topic"])
print(f"rules matched {by_rule} messages, p50 {statistics.median(rules_ms):.3f} ms; on-topic check ran on "
      f"{len(topic_ms)}, p50 {statistics.median(topic_ms):.0f} ms, max {topic_ms[-1]:.0f} ms")
