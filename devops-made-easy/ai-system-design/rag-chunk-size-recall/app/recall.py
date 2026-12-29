"""recall.py: measure recall@k of one or more chunk tables against questions.json.

Usage: python recall.py TABLE [TABLE ...] [--misses]
A question is found at k when one of the top k chunks contains its evidence text.
"tokens@3" is the mean number of chat-model tokens in the three chunks a question sends to the model.
"""
import json, sys
from lab import CHAT_MODEL, client, connect, embed, search

tables = [a for a in sys.argv[1:] if not a.startswith("--")]
questions = json.load(open("questions.json"))
vectors = embed([q["question"] for q in questions], "query")


def count_tokens(conn, table):
    """Ask the chat model's tokenizer once per chunk, through Ollama, and keep the count in the table."""
    conn.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS tokens int")
    for source, body in conn.execute(f"SELECT source, body FROM {table} WHERE tokens IS NULL").fetchall():
        r = client.post("/api/generate", json={"model": CHAT_MODEL, "prompt": body, "raw": True,
                                               "stream": False, "options": {"num_predict": 1}})
        conn.execute(f"UPDATE {table} SET tokens = %s WHERE source = %s", (r.json()["prompt_eval_count"], source))
    return dict(conn.execute(f"SELECT source, tokens FROM {table}").fetchall())


print(f"{'table':<10}{'chunks':>7}{'words':>7}{'recall@1':>10}{'recall@3':>10}{'recall@5':>10}{'tokens@3':>10}")
with connect() as conn:
    for table in tables:
        tokens = count_tokens(conn, table)
        n, avg_words = conn.execute(f"SELECT count(*), avg(words) FROM {table}").fetchone()
        found, sent, misses = {1: 0, 3: 0, 5: 0}, 0, []
        for q, v in zip(questions, vectors):
            hits = search(conn, table, v, 5)
            ranks = [i for i, h in enumerate(hits, 1) if q["evidence"] in h["text"]]
            for k in found:
                found[k] += bool(ranks) and ranks[0] <= k
            sent += sum(tokens[h["source"]] for h in hits[:3])
            if not ranks or ranks[0] > 3:
                misses.append(f"  {q['id']} {q['question']}\n      top: {hits[0]['source']}  wanted: {q['source']}")
        total = len(questions)
        print(f"{table:<10}{n:>7}{float(avg_words):>7.0f}" + "".join(f"{found[k] / total:>10.2f}" for k in found)
              + f"{sent / total:>10.0f}")
        if "--misses" in sys.argv:
            print("\n".join(misses) or "  no misses at k=3")
