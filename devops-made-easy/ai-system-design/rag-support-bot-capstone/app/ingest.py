"""ingest.py: chunk the runbooks, embed every chunk and store it in pgvector.

Usage: python ingest.py [--size WORDS --overlap WORDS] [--titles] [--table NAME]
--size 0 (the default) means one chunk per runbook section.
--titles starts every chunk with its runbook and section name, such as "orders-db, Backups:".
"""
import argparse, time
from lab import connect, embed, load_chunks

p = argparse.ArgumentParser()
p.add_argument("--size", type=int, default=0)
p.add_argument("--overlap", type=int, default=0)
p.add_argument("--titles", action="store_true")
p.add_argument("--table", default="chunks")
a = p.parse_args()

chunks = load_chunks(size=a.size, overlap=a.overlap)
if a.titles:
    chunks = [(s, s.replace(".md#", ", ").split(".md@")[0] + ": " + t) for s, t in chunks]
start = time.perf_counter()
vectors = embed([text for _, text in chunks], "document")
seconds = time.perf_counter() - start
with connect() as conn:
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    conn.execute(f"DROP TABLE IF EXISTS {a.table}")
    conn.execute(f"CREATE TABLE {a.table} (source text, body text, words int, embedding vector(768))")
    for (source, text), v in zip(chunks, vectors):
        conn.execute(f"INSERT INTO {a.table} VALUES (%s, %s, %s, %s::vector)", (source, text, len(text.split()), str(v)))
    # The keyword half of hybrid search reads this column. DROP TABLE removed it, so add it back every time.
    conn.execute(f"ALTER TABLE {a.table} ADD COLUMN tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', body)) STORED")
    conn.execute(f"CREATE INDEX {a.table}_tsv ON {a.table} USING gin (tsv)")
words = sum(len(t.split()) for _, t in chunks)
print(f"{a.table}: {len(chunks)} chunks, {words} words, embedded in {seconds:.1f} s")
