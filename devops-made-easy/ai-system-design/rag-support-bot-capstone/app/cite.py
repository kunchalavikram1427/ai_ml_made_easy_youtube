"""cite.py: build the prompt from parts, ask for an answer with citations as JSON, check it in code.

Usage: python cite.py "question" [--mode schema|enum|json|prompt|text] [--show-prompt]
  schema  Ollama structured outputs: format is the JSON schema of Answer (the default)
  enum    the same schema, with citations limited to the ids of the chunks retrieved for this question
  json    format "json": any valid JSON, the shape is up to the model
  prompt  no format: the rules ask for JSON, nothing enforces it
  text    the lab's plain-text prompt (prompts/answer.txt), for comparison
"""
import json, os, pathlib, sys
from pydantic import BaseModel, ValidationError
from lab import CHAT_MODEL, SEED, client, connect, embed, search

TOP_K = int(os.environ.get("TOP_K", "3"))
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "120"))
RULES = pathlib.Path("prompts/cite.txt").read_text().strip()
PLAIN = pathlib.Path("prompts/answer.txt").read_text().strip()


class Answer(BaseModel):
    answer: str
    citations: list[str]
    refused: bool


def retrieve(question, k=TOP_K):
    with connect() as conn:
        return search(conn, "chunks", embed([question], "query")[0], k)


def enum_schema(hits):
    """Answer's schema, with each citation restricted to an id that was retrieved."""
    schema = Answer.model_json_schema()
    schema["properties"]["citations"]["items"] = {"type": "string", "enum": [h["source"] for h in hits]}
    return schema


def build_prompt(question, hits):
    """Data first, each chunk in a tag with its id, and the question last."""
    chunks = "\n".join(f'<chunk id="{h["source"]}">\n{h["text"]}\n</chunk>' for h in hits)
    return f"<chunks>\n{chunks}\n</chunks>\n\n<question>{question}</question>"


def ask(question, hits, mode="schema", schema=None, max_tokens=MAX_TOKENS):
    if mode == "text":  # the lab's own prompt, as main.py sends it
        context = "\n\n".join(f"[{h['source']}]\n{h['text']}" for h in hits)
        system, user = PLAIN, f"Runbook sections:\n{context}\n\nQuestion: {question}"
    else:
        system, user = RULES, build_prompt(question, hits)
    body = {"model": CHAT_MODEL, "stream": False,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "options": {"num_predict": max_tokens, "temperature": 0,
                        **({} if SEED == "none" else {"seed": int(SEED)})}}
    if mode == "schema":
        body["format"] = schema or Answer.model_json_schema()
    elif mode == "enum":
        body["format"] = enum_schema(hits)
    elif mode == "json":
        body["format"] = "json"
    r = client.post("/api/chat", json=body)
    r.raise_for_status()
    return r.json()


def check(text, hits):
    """Validate the reply in code. Returns (Answer or None, list of problems)."""
    try:
        a = Answer.model_validate_json(text)
    except ValidationError as e:
        err = e.errors()[0]
        return None, [f"not an Answer: {err['type']} at {'.'.join(map(str, err['loc'])) or 'top level'}"]
    retrieved = {h["source"] for h in hits}
    problems = [f"cites {c!r}, which was not retrieved" for c in a.citations if c not in retrieved]
    if not a.refused and not a.citations:
        problems.append("answers without a citation")
    if a.refused and a.citations:
        problems.append("refuses but cites chunks")
    return a, problems


if __name__ == "__main__":
    question = sys.argv[1]
    mode = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else "schema"
    hits = retrieve(question)
    if "--show-prompt" in sys.argv:
        print(build_prompt(question, hits), "\n")
    reply = ask(question, hits, mode)
    text = reply["message"]["content"]
    print(f"retrieved: {', '.join(h['source'] for h in hits)}")
    print(f"tokens in {reply['prompt_eval_count']}, out {reply['eval_count']}, "
          f"model {reply['total_duration'] / 1e6:.0f} ms")
    print(f"reply: {text.strip()}")
    if mode != "text":
        a, problems = check(text, hits)
        print("check: " + ("; ".join(problems) if problems else "OK"))
