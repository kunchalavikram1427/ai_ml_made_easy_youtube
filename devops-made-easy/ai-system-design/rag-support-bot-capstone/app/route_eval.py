"""route_eval.py: score routers against labelled messages: accuracy, a confusion table per router,
and the time each router adds per message (p50 and p95).

Usage: python route_eval.py ROUTER [ROUTER ...] [--set FILE] [--prompt FILE] [--examples FILE] [--guard]
ROUTER is rules, rules-chat-first or an Ollama model name. --set defaults to routes.json; a set
without a "route" field (questions.json) counts every message as search.
Before a model runs, it is unloaded (which empties its prompt cache) and warmed up with one message
that is not in the set. Results go to results/ROUTER-SET.json for rewrite_recall.py."""
import json, pathlib, sys, time
from router import ROUTES, guard, llm, rules, unload


def opt(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


set_file, prompt, examples = opt("--set", "routes.json"), opt("--prompt", "prompts/route.txt"), opt("--examples", None)
routers = [a for a in sys.argv[1:] if not a.startswith("--") and a not in (set_file, prompt, examples)]
items = json.load(open(set_file))
for it in items:
    it.setdefault("route", "search")
    it.setdefault("query", it.get("question"))
counts = {r: sum(it["route"] == r for it in items) for r in ROUTES}
print(f"{set_file}: {len(items)} messages (" + ", ".join(f"{r} {n}" for r, n in counts.items() if n) + ")"
      + (f", prompt {prompt}" if prompt != "prompts/route.txt" else "") + (f", examples {examples}" if examples else "")
      + (", with the guard" if "--guard" in sys.argv else ""))


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, round(p / 100 * (len(values) - 1)))]


tables, rows = {}, []
pathlib.Path("results").mkdir(exist_ok=True)
for name in routers:
    if name.startswith("rules"):
        def run(m, chat_first=name == "rules-chat-first"):
            start = time.perf_counter()
            route = rules(m, chat_first)
            return {"route": route, "query": m, "ms": (time.perf_counter() - start) * 1000, "ok": True}
    else:
        unload(name)
        llm("Which runbooks are there?", name, prompt, examples)  # loads the model; not timed
        def run(m):
            return llm(m, name, prompt, examples)
    results = {}
    for it in items:
        out = run(it["query"])
        if "--guard" in sys.argv:
            out["route"] = guard(it["query"], out["route"])
        results[it["id"]] = out
    stem = pathlib.Path(set_file).stem
    json.dump(results, open(f"results/{name.replace(':', '-')}-{stem}.json", "w"), indent=1)
    right = sum(results[it["id"]]["route"] == it["route"] for it in items)
    ms = [r["ms"] for r in results.values()]
    bad = sum(not r["ok"] for r in results.values())
    rows.append(f"{name:<18}{right:>3}/{len(items):<4}{right / len(items):>9.2f}{pct(ms, 50):>9.1f}{pct(ms, 95):>9.1f}{bad:>10}")
    tables[name] = results

print(f"{'router':<18}{'right':<8}{'accuracy':>9}{'p50 ms':>9}{'p95 ms':>9}{'bad JSON':>10}")
print("\n".join(rows))
for name, results in tables.items():
    used = [r for r in ROUTES if counts[r]]
    print(f"\n{name}: rows are the right route, columns the route chosen")
    print(f"{'':<8}" + "".join(f"{r:>8}" for r in ROUTES) + f"{'right':>8}")
    for true in used:
        mine = [it for it in items if it["route"] == true]
        cells = [sum(results[it['id']]["route"] == r for it in mine) for r in ROUTES]
        print(f"{true:<8}" + "".join(f"{c:>8}" for c in cells) + f"{cells[ROUTES.index(true)] / len(mine):>8.2f}")
    for it in items:
        got = results[it["id"]]
        if got["route"] != it["route"]:
            print(f"  {it['id']} {it['route']} -> {got['route']}: {it['query']}")
