"""main.py: the ask API. One request = embed the question, retrieve runbook sections, ask the model."""
import collections, os, pathlib, re, threading, time
import httpx
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Status, StatusCode
from lab import CHAT_MODEL, EMBED_MODEL, chat, connect, embed, search

TOP_K = int(os.environ.get("TOP_K", "3"))
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "120"))
TEMPERATURE = float(os.environ.get("TEMPERATURE", "0"))
MAX_INFLIGHT = int(os.environ.get("MAX_INFLIGHT", "0"))  # 0 means no limit
FALLBACK_MODEL = os.environ.get("FALLBACK_MODEL", "")  # empty means no fallback
FALLBACK_TIMEOUT_S = float(os.environ.get("FALLBACK_TIMEOUT_S", "30"))
RETRY_BUDGET = float(os.environ.get("RETRY_BUDGET", "1"))  # fallbacks allowed per request in the last minute
RATE_PER_MIN = int(os.environ.get("RATE_PER_MIN", "0"))  # requests per user per minute, 0 means no limit
PROMPT = pathlib.Path("prompts/answer.txt").read_text().strip()

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("ask-api")
app = FastAPI()
FastAPIInstrumentor.instrument_app(app)
inflight, lock = 0, threading.Lock()
recent = {"requests": collections.deque(), "fallbacks": collections.deque()}  # times in the last minute
per_user = collections.defaultdict(collections.deque)


class Ask(BaseModel):
    question: str
    user: str = "anonymous"


def ms(start):
    return round((time.perf_counter() - start) * 1000)


def gen_ai(span, operation, model):
    span.set_attribute("gen_ai.operation.name", operation)
    span.set_attribute("gen_ai.provider.name", "ollama")
    span.set_attribute("gen_ai.request.model", model)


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


def generate(model, context, question, timeout=None):
    """One chat call in its own span, named and tagged the way the GenAI conventions say."""
    with tracer.start_as_current_span(f"chat {model}", kind=trace.SpanKind.CLIENT) as span:
        gen_ai(span, "chat", model)
        span.set_attribute("gen_ai.request.max_tokens", MAX_TOKENS)
        span.set_attribute("gen_ai.request.temperature", TEMPERATURE)
        span.set_attribute("app.fallback", model != CHAT_MODEL)
        try:
            reply = chat(PROMPT, f"Runbook sections:\n{context}\n\nQuestion: {question}", MAX_TOKENS, TEMPERATURE,
                         model=model, timeout=timeout)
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


def answer(question):
    timings, t0 = {}, time.perf_counter()
    with tracer.start_as_current_span(f"embeddings {EMBED_MODEL}", kind=trace.SpanKind.CLIENT) as span:
        gen_ai(span, "embeddings", EMBED_MODEL)
        start = time.perf_counter()
        vector = embed([question], "query")[0]
        timings["embed"] = ms(start)
    with tracer.start_as_current_span("retrieval chunks", kind=trace.SpanKind.CLIENT) as span:
        span.set_attribute("gen_ai.operation.name", "retrieval")
        span.set_attribute("gen_ai.data_source.id", "chunks")
        start = time.perf_counter()
        with connect() as conn:
            hits = search(conn, "chunks", vector, TOP_K)
        timings["retrieve"] = ms(start)
    context = "\n\n".join(f"[{h['source']}]\n{h['text']}" for h in hits)
    start = time.perf_counter()
    try:
        reply = generate(CHAT_MODEL, context, question)
    except (httpx.TimeoutException, httpx.HTTPStatusError):  # too slow, or the model server said no
        if not FALLBACK_MODEL:
            raise
        if not may_fall_back():
            trace.get_current_span().set_attribute("app.retry_budget_spent", True)
            raise
        timings["primary_failed"] = ms(start)
        start = time.perf_counter()
        reply = generate(FALLBACK_MODEL, context, question, timeout=FALLBACK_TIMEOUT_S)
    timings["generate"] = ms(start)
    tokens = {"input": reply["prompt_eval_count"], "output": reply["eval_count"]}
    text = reply["message"]["content"].strip()
    cited = [h["source"] for h in hits if h["source"] in text]
    timings["total"] = ms(t0)
    return {"answer": text, "model": reply["model"], "cited": cited, "retrieved": {h["source"]: h["score"] for h in hits},
            "tokens": tokens, "ms": timings}
