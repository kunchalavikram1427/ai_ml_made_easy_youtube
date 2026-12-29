"""grounding.py: two checks of an answer against the chunks it cites.

code_check()  each number and name the pattern finds in the answer must appear in a cited chunk (no model)
grade()       a model grader reads the chunks and the answer and says whether they support it
Usage: python grounding.py "question" "answer" CHUNK_ID [CHUNK_ID ...] [--normalise] [--grader PROMPT]
"""
import pathlib, re, sys, time
from pydantic import BaseModel, ValidationError
from lab import CHAT_MODEL, client, connect

WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
         "eight": "8", "nine": "9", "ten": "10", "twelve": "12", "fifteen": "15", "twenty": "20"}
FACT = re.compile(r"#[\w-]+"                       # channels: #dba-oncall
                  r"|(?<![\w.-])[A-Za-z]+(?:[-.][A-Za-z]+)+"  # services, flags, commands: sms.provider
                  r"|\d[\d,:]*\d|\d"                # numbers and times: 8443, 5,000, 10:00
                  r"|\b(?:" + "|".join(WORDS) + r")\b"  # numbers written as words
                  r"|(?<![.!?] )(?<!^)\b[A-Z][a-zA-Z]+\b")  # capitalised names, not first in a sentence


def chunk_text(ids):
    with connect() as conn:
        rows = conn.execute("SELECT source, body FROM chunks WHERE source = ANY(%s)", (ids,)).fetchall()
    return dict(rows)


def norm(text, normalise):
    text = text.lower()
    return re.sub(r"\b(" + "|".join(WORDS) + r")\b", lambda m: WORDS[m.group(1)], text) if normalise else text


def code_check(answer, chunks, normalise=False):
    """Return the facts in the answer that no cited chunk contains. An empty list is a pass."""
    source = norm(" ".join(chunks.values()), normalise)
    facts = {norm(f, normalise) for f in FACT.findall(answer.strip())}
    return sorted(f for f in facts if not re.search(r"(?<![\w#.-])" + re.escape(f) + r"(?![\w-])", source))


class Verdict(BaseModel):
    supported: bool
    reason: str


def grade(question, answer, chunks, prompt="prompts/grade.txt"):
    """Ask the model grader. Returns (supported, reason, milliseconds)."""
    data = "\n".join(f'<chunk id="{k}">\n{v}\n</chunk>' for k, v in chunks.items())
    start = time.perf_counter()
    r = client.post("/api/chat", json={
        "model": CHAT_MODEL, "stream": False, "format": Verdict.model_json_schema(),
        "messages": [{"role": "system", "content": pathlib.Path(prompt).read_text().strip()},
                     {"role": "user", "content": f"{data}\n\n<question>{question}</question>\n<answer>{answer}</answer>"}],
        "options": {"num_predict": 80, "temperature": 0, "seed": 7}})
    r.raise_for_status()
    ms = round((time.perf_counter() - start) * 1000)
    try:
        v = Verdict.model_validate_json(r.json()["message"]["content"])
    except ValidationError:  # cut off by num_predict, or not a Verdict: treat it as a flag
        return False, f"the grader's reply did not parse (done_reason {r.json().get('done_reason')})", ms
    return v.supported, v.reason, ms


if __name__ == "__main__":
    prompt = sys.argv.pop(sys.argv.index("--grader") + 1) if "--grader" in sys.argv else "prompts/grade.txt"
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    question, answer, ids = args[0], args[1], args[2:]
    chunks = chunk_text(ids)
    print(f"facts: {sorted(set(FACT.findall(answer)))}")
    missing = code_check(answer, chunks, "--normalise" in sys.argv)
    print("code check: " + (f"FLAG, not in the cited chunk: {missing}" if missing else "pass"))
    ok, reason, ms = grade(question, answer, chunks, prompt)
    print(f"grader: {'pass' if ok else 'FLAG'} ({reason}) {ms} ms")
