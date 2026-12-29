"""main.py: the ask API as one pipeline, every stage from the AI System Design series in order:
route -> embed -> cache -> retrieve (hybrid, re-rank) -> answer with citations -> grounding check,
with a fallback model when the answer model is too slow. Each stage has a setting that turns it off."""
import collections, os, pathlib, threading, time
import httpx, redis
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Status, StatusCode
import hybrid, router, semcache
from cite import RULES as CITE_RULES, build_prompt, check as check_citations, enum_schema
from grounding import code_check, grade
from lab import CHAT_MODEL, EMBED_MODEL, chat, connect, embed

TOP_K = int(os.environ.get("TOP_K", "3"))
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "120"))
TEMPERATURE = float(os.environ.get("TEMPERATURE", "0"))
MAX_INFLIGHT = int(os.environ.get("MAX_INFLIGHT", "0"))  # 0 means no limit
ANSWER_TIMEOUT_S = float(os.environ.get("ANSWER_TIMEOUT_S", os.environ.get("MODEL_TIMEOUT_S", "60")))  # the answer call only
FALLBACK_MODEL = os.environ.get("FALLBACK_MODEL", "")  # empty or "off" means no fallback
FALLBACK_TIMEOUT_S = float(os.environ.get("FALLBACK_TIMEOUT_S", "30"))
RETRY_BUDGET = float(os.environ.get("RETRY_BUDGET", "1"))  # fallbacks allowed per request in the last minute
RATE_PER_MIN = int(os.environ.get("RATE_PER_MIN", "0"))  # requests per user per minute, 0 means no limit
# The stages. Each one's "off" value gives the API as it was before that stage's guide.
ROUTER_MODEL = os.environ.get("ROUTER_MODEL", "off")  # a small model that routes each message, or off
CACHE_THRESHOLD = float(os.environ.get("CACHE_THRESHOLD", "0"))  # cosine distance for a cache hit, 0 is off
CACHE_VERSION = os.environ.get("CACHE_VERSION", "v1")  # the version tag on cached answers
RETRIEVAL = os.environ.get("RETRIEVAL", "vector")  # vector, or hybrid (vector and keyword, fused)
RERANK_TOP = int(os.environ.get("RERANK_TOP", "0"))  # re-rank the first N hits, 0 is off
ANSWER_FORMAT = os.environ.get("ANSWER_FORMAT", "text")  # text, or cite (JSON with chunk IDs)
GROUNDING = os.environ.get("GROUNDING", "off")  # code (facts must be in the cited chunks), grader (code, then a model), or off
PROMPT = pathlib.Path("prompts/answer.txt").read_text().strip()
REFUSAL = "The runbooks do not cover this."
BLOCKED = "I can't give a checked answer to that. Please look at the runbooks or ask in #incident-room."
REPLIES = {"refuse": REFUSAL, "person": "This needs a person. Ask the on-call engineer in #incident-room.",
           "chat": "Hello. Ask me anything about the runbooks."}
FALLBACK_MODEL = "" if FALLBACK_MODEL == "off" else FALLBACK_MODEL

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("ask-api")
app = FastAPI()
FastAPIInstrumentor.instrument_app(app)
inflight, lock = 0, threading.Lock()
recent = {"requests": collections.deque(), "fallbacks": collections.deque()}  # times in the last minute
per_user = collections.defaultdict(collections.deque)
try:
    semcache.r.execute_command("FT.INFO", "answers")
except redis.ResponseError:  # no index yet: create an empty one
    semcache.reset()


class Ask(BaseModel):
    question: str
    user: str = "anonymous"


def ms(start):
    return round((time.perf_counter() - start) * 1000)


def gen_ai(span, operation, model):
    span.set_attribute("gen_ai.operation.name", operation)
    span.set_attribute("gen_ai.provider.name", "ollama")
    span.set_attribute("gen_ai.request.model", model)


def stage(name):
    """One span per stage, so Jaeger shows the time each stage adds."""
    return tracer.start_as_current_span(name)


def last_minute(times, now):
    while times and times[0] < now - 60:
        times.popleft()
    return len(times)


def may_fall_back():
    """The retry budget: fallbacks in the last minute stay under RETRY_BUDGET times the requests."""
    with lock:
        now = time.monotonic()
        if last_minute(recent["fallbacks"], now) >= max(1, RETRY_BUDGET * last_minute(recent["requests"], now)):
            return False
        recent["fallbacks"].append(now)
        return True


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.post("/ask")
def ask(body: Ask):
    global inflight
    with lock:
        now = time.monotonic()
        if RATE_PER_MIN and last_minute(per_user[body.user], now) >= RATE_PER_MIN:
            trace.get_current_span().set_attribute("error.type", "rate_limited")
            return JSONResponse({"error": "rate limited"}, status_code=429, headers={"Retry-After": "10"})
        per_user[body.user].append(now)
        if MAX_INFLIGHT and inflight >= MAX_INFLIGHT:
            return JSONResponse({"error": "busy"}, status_code=503, headers={"Retry-After": "2"})
        inflight += 1
        recent["requests"].append(now)
    try:
        return answer(body.question)
    except httpx.TimeoutException:
        trace.get_current_span().set_attribute("error.type", "timeout")
        return JSONResponse({"error": "model timeout"}, status_code=504)
    except httpx.HTTPStatusError as e:
        if e.response.status_code != 503:
            raise
        # The model server's queue is full: pass its "busy" on, so the client can retry later
        trace.get_current_span().set_attribute("error.type", "model_busy")
        return JSONResponse({"error": "model server busy"}, status_code=503, headers={"Retry-After": "2"})
    finally:
        with lock:
            inflight -= 1


def generate(model, hits, question, timeout=None):
    """One answer call in its own span, named and tagged the way the GenAI conventions say.
    ANSWER_FORMAT=cite sends the chunks in tags with their IDs and holds the reply to the Answer schema,
    with citations limited to the IDs retrieved for this question."""
    if ANSWER_FORMAT == "cite":
        system, user, schema = CITE_RULES, build_prompt(question, hits), enum_schema(hits)
    else:
        context = "\n\n".join(f"[{h['source']}]\n{h['text']}" for h in hits)
        system, user, schema = PROMPT, f"Runbook sections:\n{context}\n\nQuestion: {question}", None
    with tracer.start_as_current_span(f"chat {model}", kind=trace.SpanKind.CLIENT) as span:
        gen_ai(span, "chat", model)
        span.set_attribute("gen_ai.request.max_tokens", MAX_TOKENS)
        span.set_attribute("gen_ai.request.temperature", TEMPERATURE)
        span.set_attribute("app.fallback", model != CHAT_MODEL)
        try:
            reply = chat(system, user, MAX_TOKENS, TEMPERATURE, model=model, timeout=timeout, schema=schema)
        except (httpx.TimeoutException, httpx.HTTPStatusError) as e:
            error = "timeout" if isinstance(e, httpx.TimeoutException) else str(e.response.status_code)
            span.set_attribute("error.type", error)
            span.set_status(Status(StatusCode.ERROR, f"model {error}"))
            raise
        span.set_attribute("gen_ai.response.model", reply["model"])
        span.set_attribute("gen_ai.usage.input_tokens", reply["prompt_eval_count"])
        span.set_attribute("gen_ai.usage.output_tokens", reply["eval_count"])
        span.set_attribute("ollama.load_ms", round(reply.get("load_duration", 0) / 1e6))
        return reply


def read_answer(reply, hits):
    """Return (answer text, cited chunk IDs, problems). In text mode the IDs are the sources it names."""
    text = reply["message"]["content"].strip()
    if ANSWER_FORMAT != "cite":
        return text, [h["source"] for h in hits if h["source"] in text], []
    a, problems = check_citations(text, hits)
    return (REFUSAL if a.refused else a.answer, a.citations, problems) if a else (REFUSAL, [], problems)


def content_version(conn):
    """A hash of every chunk: it changes whenever ingest.py stores different runbook text."""
    return conn.execute("SELECT left(md5(string_agg(source || body, '' ORDER BY source)), 12) FROM chunks").fetchone()[0]


def answer(question):
    timings, tokens, t0 = {}, {}, time.perf_counter()
    out = {"route": "search", "cache": None, "model": None, "citations": [], "grounding": None}
    if ROUTER_MODEL != "off":
        with stage("route") as span:
            start = time.perf_counter()
            routed = router.llm(question, ROUTER_MODEL, examples="prompts/route-examples.json")
            out["route"] = router.guard(question, routed["route"])
            tokens["route"] = routed["tokens"]["input"] + routed["tokens"]["output"]
            span.set_attribute("app.route", out["route"])
            timings["route"] = ms(start)
        if out["route"] != "search":  # refuse, person or chat: answer at once, no retrieval, no model
            timings["total"] = ms(t0)
            return dict(out, answer=REPLIES[out["route"]], tokens={"input": 0, "output": 0}, calls=tokens, ms=timings)
    with tracer.start_as_current_span(f"embeddings {EMBED_MODEL}", kind=trace.SpanKind.CLIENT) as span:
        gen_ai(span, "embeddings", EMBED_MODEL)
        start = time.perf_counter()
        vector = embed([question], "query")[0]
        timings["embed"] = ms(start)
    conn = connect()
    try:
        version = None
        if CACHE_THRESHOLD:
            with stage("cache lookup") as span:
                start = time.perf_counter()
                version = content_version(conn) if CACHE_VERSION == "content" else CACHE_VERSION
                hit = semcache.lookup(vector, CACHE_THRESHOLD, question, version)
                span.set_attribute("app.cache.hit", bool(hit))
                timings["cache"] = ms(start)
            if hit:
                out["cache"] = {"hit": True, "distance": round(hit["distance"], 3), "question": hit["question"]}
                timings["total"] = ms(t0)
                return dict(out, answer=hit["answer"], tokens={"input": 0, "output": 0}, calls=tokens, ms=timings)
            out["cache"] = {"hit": False}
        with stage("retrieve") as span:
            start = time.perf_counter()
            hits = hybrid.vector(conn, vector, 20 if RETRIEVAL == "hybrid" else TOP_K)
            if RETRIEVAL == "hybrid":
                hits = hybrid.fuse([hits, hybrid.keyword(conn, question, 20)])
            span.set_attribute("gen_ai.data_source.id", "chunks")
            span.set_attribute("app.retrieval", RETRIEVAL)
            timings["retrieve"] = ms(start)
        if RERANK_TOP:
            with stage("rerank"):
                start = time.perf_counter()
                hits = hybrid.rerank(question, hits, RERANK_TOP)
                timings["rerank"] = ms(start)
        hits = hits[:TOP_K]
        with stage("generate"):
            start = time.perf_counter()
            model = CHAT_MODEL
            try:
                reply = generate(CHAT_MODEL, hits, question, timeout=ANSWER_TIMEOUT_S)
            except (httpx.TimeoutException, httpx.HTTPStatusError):  # too slow, or the model server said no
                if not FALLBACK_MODEL:
                    raise
                if not may_fall_back():
                    trace.get_current_span().set_attribute("app.retry_budget_spent", True)
                    raise
                timings["primary_failed"] = ms(start)
                model = FALLBACK_MODEL
                reply = generate(FALLBACK_MODEL, hits, question, timeout=FALLBACK_TIMEOUT_S)
            text, cited, problems = read_answer(reply, hits)
            tokens["answer"] = reply["prompt_eval_count"] + reply["eval_count"]
            timings["generate"] = ms(start)
        out.update(model=reply["model"], citations=cited)
        if GROUNDING != "off":
            with stage("grounding") as span:
                start = time.perf_counter()
                chunks = {h["source"]: h["text"] for h in hits if h["source"] in cited} or {h["source"]: h["text"] for h in hits}
                missing = [] if text == REFUSAL else code_check(text, chunks, normalise=True)
                if GROUNDING == "grader" and text != REFUSAL and not (missing or problems):
                    supported, reason, _ = grade(question, text, chunks, "prompts/grade-v2.txt")
                    problems = problems + ([] if supported else [f"grader: {reason}"])
                out["grounding"] = {"ok": not (missing or problems), "missing": missing, "problems": problems}
                span.set_attribute("app.grounding.ok", out["grounding"]["ok"])
                if not out["grounding"]["ok"]:  # never show an answer the check could not back
                    text = BLOCKED
                timings["grounding"] = ms(start)
        # Store only what passed every check, from the main model: a cached mistake is served again and again
        if CACHE_THRESHOLD and model == CHAT_MODEL and text != REFUSAL and (out["grounding"] or {"ok": True})["ok"]:
            semcache.store(vector, question, text, version=version, tokens=tokens["answer"])
    finally:
        conn.close()
    timings["total"] = ms(t0)
    return dict(out, answer=text, retrieved=[h["source"] for h in hits],
                tokens={"input": reply["prompt_eval_count"], "output": reply["eval_count"]}, calls=tokens, ms=timings)
