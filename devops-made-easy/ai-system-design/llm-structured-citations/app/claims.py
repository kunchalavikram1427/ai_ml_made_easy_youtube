"""claims.py: a richer schema, one claim per fact with its chunk id and a quote, on a small model.

Usage: python claims.py [N]   the first N questions in questions.json (default 6)
Two versions of the schema: claims may be empty, and claims must hold at least one item
(minItems 1). A reply counts only if it parses, has at least one claim, and every quote is
copied word for word from the chunk it names, at least five words long.
"""
import json, sys
from pydantic import BaseModel, Field, ValidationError
from cite import ask, retrieve


class Claim(BaseModel):
    text: str
    chunk_id: str
    quote: str


class Claims(BaseModel):
    claims: list[Claim]
    refused: bool


class AtLeastOne(Claims):
    claims: list[Claim] = Field(min_length=1)


n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
for name, model in (("claims may be empty", Claims), ("minItems 1", AtLeastOne)):
    rule = {k: v for k, v in model.model_json_schema()["properties"]["claims"].items() if k != "title"}
    print(f"== {name}: {json.dumps(rule)}")
    good = 0
    for c in json.load(open("questions.json"))[:n]:
        hits = retrieve(c["question"])
        chunks = {h["source"]: h["text"] for h in hits}
        reply = ask(c["question"], hits, schema=model.model_json_schema())
        try:
            claims = model.model_validate_json(reply["message"]["content"]).claims
        except ValidationError as e:
            print(f"{c['id']} does not parse ({e.errors()[0]['type']}), stopped by {reply['done_reason']} "
                  f"after {reply['eval_count']} tokens")
            continue
        copied = sum(len(cl.quote.split()) >= 5 and cl.quote.strip() in chunks.get(cl.chunk_id, "") for cl in claims)
        ok = bool(claims) and copied == len(claims)
        good += ok
        print(f"{c['id']} {len(claims)} claims, {copied} quotes copied from their chunk, "
              f"{reply['eval_count']} tokens{'' if ok else '  <-- rejected'}")
    print(f"usable: {good}/{n}")
