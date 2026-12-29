"""hybrid.py: the retrieval stages of a hybrid search, each one a function.
  vector(conn, v, k)            pgvector cosine search on the chunks table (lab.search)
  keyword(conn, text, k, mode)  PostgreSQL full-text search, ranked with ts_rank. websearch_to_tsquery
                                turns the text into lexemes joined by AND; mode "or" joins them by OR
  fuse(lists, weights, k)       reciprocal rank fusion: score = sum of weight / (k + rank)
  rerank(question, hits, n)     re-score the first n hits with the cross-encoder service, best first"""
import os
import httpx
from lab import search

RERANK_URL = os.environ.get("RERANK_URL", "http://rerank:8080")
QUERY = {"and": "websearch_to_tsquery('english', %s)",
         "or": "replace(websearch_to_tsquery('english', %s)::text, ' & ', ' | ')::tsquery"}


def vector(conn, v, k):
    return search(conn, "chunks", v, k)


def keyword(conn, text, k, mode="or"):
    rows = conn.execute(
        f"WITH query AS (SELECT {QUERY[mode]} AS q) SELECT source, body, ts_rank(tsv, q) FROM chunks, query "
        "WHERE tsv @@ q ORDER BY 3 DESC, source LIMIT %s", (text, k)).fetchall()
    return [{"source": s, "text": t, "score": round(sc, 3)} for s, t, sc in rows]


def fuse(lists, weights=None, k=60):
    """Each list votes for its hits by rank, not by score, so cosine and ts_rank never need the same scale."""
    weights = weights or [1] * len(lists)
    scores, hits = {}, {}
    for hits_in, w in zip(lists, weights):
        for rank, h in enumerate(hits_in, 1):
            scores[h["source"]] = scores.get(h["source"], 0) + w / (k + rank)
            hits[h["source"]] = h
    order = sorted(scores, key=lambda s: (-scores[s], s))
    return [dict(hits[s], score=round(scores[s], 4)) for s in order]


def rerank(question, hits, n):
    """Send the first n hits to the cross-encoder; the rest keep their order behind them."""
    top = hits[:n]
    r = httpx.post(f"{RERANK_URL}/rerank", json={"query": question, "texts": [h["text"] for h in top]}, timeout=120)
    r.raise_for_status()
    scored = sorted(zip(r.json()["scores"], range(len(top))), key=lambda p: -p[0])
    return [dict(top[i], score=round(s, 2)) for s, i in scored] + hits[n:]
