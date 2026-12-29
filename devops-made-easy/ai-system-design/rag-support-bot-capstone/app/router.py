"""router.py: decide what to do with a message before retrieval: search the runbooks, refuse,
hand it to a person, or reply to small talk. Two kinds of router share one interface:
  rules(message)        keyword rules, no model
  llm(message, model)   one call to a small chat model, which also rewrites the message as a search query
Usage: python router.py MODEL_OR_rules "message" [--prompt FILE] [--examples FILE] [--guard]"""
import json, pathlib, re, sys, time
from lab import OLLAMA, SEED, client

ROUTES = ["search", "refuse", "person", "chat"]
SCHEMA = {"type": "object", "required": ["route", "query"],
          "properties": {"route": {"type": "string", "enum": ROUTES}, "query": {"type": "string"}}}
CHAT = re.compile(r"^(hi|hello|hey|thanks|thank you|lol|haha|ok|cool|nice|good (morning|night)|bye|you're)\b", re.I)
PERSON = re.compile(r"\b(approve|page the|someone|human|escalate|grant|tell my|open an incident|revoke my|take my)\b", re.I)
TERMS = re.compile(r"\b(checkout|pay|card|orders?|db|database|wal|replica|backup|paged?|on-?call|ack|deploy|freeze|"
                   r"release|train|rollback|canary|flag|cert|certificate|search|reindex|index|email|sms|texts?|"
                   r"portal|access|ssh|laptop|incident|error|timing out|timeout|refused)", re.I)


def rules(message, chat_first=False):
    """Keyword rules. chat_first=True checks for small talk before anything else (the bug in "When it goes wrong")."""
    if chat_first and CHAT.search(message):
        return "chat"
    if PERSON.search(message):
        return "person"
    if TERMS.search(message):
        return "search"
    return "chat" if CHAT.search(message) else "refuse"


def guard(message, route):
    """A cheap check after a model: a message that names one of our systems is never refused or
    treated as small talk. A wrong search costs one retrieval; a dropped incident costs much more."""
    return "search" if route in ("refuse", "chat") and TERMS.search(message) else route


def llm(message, model, prompt="prompts/route.txt", examples=None):
    """One call with a JSON schema, so the model can only answer with a known route and a query string.
    examples is a JSON file of worked examples, sent as earlier turns of the conversation."""
    system = pathlib.Path(prompt).read_text().strip()
    wrap = (lambda m: f"<message>\n{m}\n</message>") if "<message>" in system else (lambda m: m)
    turns = []
    for ex in json.load(open(examples)) if examples else []:
        turns += [{"role": "user", "content": wrap(ex["message"])},
                  {"role": "assistant", "content": json.dumps({"route": ex["route"], "query": ex["query"]})}]
    start = time.perf_counter()
    r = client.post("/api/chat", json={
        "model": model, "stream": False, "format": SCHEMA,
        "messages": [{"role": "system", "content": system}, *turns, {"role": "user", "content": wrap(message)}],
        "options": {"temperature": 0, "num_predict": 80, **({} if SEED == "none" else {"seed": int(SEED)})}})
    ms = (time.perf_counter() - start) * 1000
    r.raise_for_status()
    body = r.json()
    try:
        out = json.loads(body["message"]["content"])
        out = {"route": out["route"], "query": out["query"].strip() or message, "ms": ms, "ok": True}
    except (ValueError, KeyError):  # cut off by num_predict, or not JSON: search with the original text
        out = {"route": "search", "query": message, "ms": ms, "ok": False}
    out["tokens"] = {"input": body.get("prompt_eval_count", 0), "output": body.get("eval_count", 0)}
    return out


def unload(model):
    """Unload a model and wait until it is gone. That also empties Ollama's prompt cache for it."""
    client.post("/api/generate", json={"model": model, "keep_alive": 0})
    while any(m["name"] == model for m in client.get("/api/ps").json()["models"]):
        time.sleep(0.5)


if __name__ == "__main__":
    opt = lambda name, default=None: sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
    prompt, examples = opt("--prompt", "prompts/route.txt"), opt("--examples")
    which, message = [a for a in sys.argv[1:] if not a.startswith("--") and a not in (prompt, examples)][:2]
    out = {"route": rules(message)} if which == "rules" else llm(message, which, prompt, examples)
    if "--guard" in sys.argv:
        out["route"] = guard(message, out["route"])
    print(json.dumps({k: round(v) if k == "ms" else v for k, v in out.items()}))
