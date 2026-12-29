"""lab.py: the parts every AISD lab shares: chunking, embeddings, the vector store and the model."""
import os, pathlib, re
import httpx, psycopg

OLLAMA = os.environ.get("OLLAMA_URL", "http://ollama:11434")
DB = os.environ.get("DATABASE_URL", "")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "nomic-embed-text")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "qwen2.5:1.5b")
SEED = os.environ.get("SEED", "7")  # "none" lets the model pick a new random seed every time
client = httpx.Client(base_url=OLLAMA, timeout=float(os.environ.get("MODEL_TIMEOUT_S", "60")))


def sections(path):
    """One chunk per '## ' section, named file#heading."""
    text = path.read_text()
    for part in re.split(r"^## ", text, flags=re.M)[1:]:
        heading, body = part.split("\n", 1)
        yield f"{path.name}#{heading.strip()}", " ".join(body.split())


def windows(path, size, overlap):
    """Fixed windows of `size` words that start every size - overlap words, named file@first-word."""
    words = " ".join(body for _, body in sections(path)).split()
    step = size - overlap
    for start in range(0, max(len(words) - overlap, 1), step):
        yield f"{path.name}@{start}", " ".join(words[start:start + size])


def load_chunks(folder="runbooks", size=0, overlap=0):
    chunks = []
    for path in sorted(pathlib.Path(folder).glob("*.md")):
        chunks += list(sections(path) if size == 0 else windows(path, size, overlap))
    return chunks


def embed(texts, kind):
    """kind is 'document' or 'query': nomic-embed-text expects a task prefix on every text."""
    r = client.post("/api/embed", json={"model": EMBED_MODEL, "input": [f"search_{kind}: {t}" for t in texts]})
    r.raise_for_status()
    return r.json()["embeddings"]


def connect():
    return psycopg.connect(DB, autocommit=True)


def search(conn, table, vector, k):
    """Exact nearest-neighbour search: <=> is cosine distance, so 1 - distance is the similarity."""
    rows = conn.execute(
        f"SELECT source, body, 1 - (embedding <=> %s::vector) FROM {table} ORDER BY embedding <=> %s::vector LIMIT %s",
        (str(vector), str(vector), k)).fetchall()
    return [{"source": s, "text": t, "score": round(sc, 3)} for s, t, sc in rows]


def chat(system, user, max_tokens, temperature, model=CHAT_MODEL, timeout=None, schema=None):
    """timeout, in seconds, overrides MODEL_TIMEOUT_S for this call (the fallback gets its own).
    schema, a JSON schema, makes Ollama's structured outputs hold the reply to that shape."""
    r = client.post("/api/chat", timeout=timeout or client.timeout, json={
        "model": model, "stream": False, **({"format": schema} if schema else {}),
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "options": {"num_predict": max_tokens, "temperature": temperature,
                    **({} if SEED == "none" else {"seed": int(SEED)})}})
    r.raise_for_status()
    return r.json()
