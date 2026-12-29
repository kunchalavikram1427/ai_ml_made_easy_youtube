"""main.py: the ask API. One request = embed the question, retrieve runbook sections, ask the model."""
import os, pathlib, re, threading, time
import httpx
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from lab import CHAT_MODEL, EMBED_MODEL, chat, connect, embed, search

TOP_K = int(os.environ.get("TOP_K", "3"))
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "120"))
TEMPERATURE = float(os.environ.get("TEMPERATURE", "0"))
MAX_INFLIGHT = int(os.environ.get("MAX_INFLIGHT", "0"))  # 0 means no limit
PROMPT = pathlib.Path("prompts/answer.txt").read_text().strip()

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("ask-api")
app = FastAPI()
FastAPIInstrumentor.instrument_app(app)
inflight, lock = 0, threading.Lock()


class Ask(BaseModel):
    question: str


def ms(start):
    return round((time.perf_counter() - start) * 1000)


def gen_ai(span, operation, model):
    span.set_attribute("gen_ai.operation.name", operation)
    span.set_attribute("gen_ai.provider.name", "ollama")
    span.set_attribute("gen_ai.request.model", model)


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.post("/ask")
def ask(body: Ask):
    global inflight
    with lock:
        if MAX_INFLIGHT and inflight >= MAX_INFLIGHT:
            return JSONResponse({"error": "busy"}, status_code=503, headers={"Retry-After": "2"})
        inflight += 1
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
    with tracer.start_as_current_span(f"chat {CHAT_MODEL}", kind=trace.SpanKind.CLIENT) as span:
        gen_ai(span, "chat", CHAT_MODEL)
        span.set_attribute("gen_ai.request.max_tokens", MAX_TOKENS)
        span.set_attribute("gen_ai.request.temperature", TEMPERATURE)
        start = time.perf_counter()
        reply = chat(PROMPT, f"Runbook sections:\n{context}\n\nQuestion: {question}", MAX_TOKENS, TEMPERATURE)
        timings["generate"] = ms(start)
        tokens = {"input": reply["prompt_eval_count"], "output": reply["eval_count"]}
        span.set_attribute("gen_ai.response.model", reply["model"])
        span.set_attribute("gen_ai.usage.input_tokens", tokens["input"])
        span.set_attribute("gen_ai.usage.output_tokens", tokens["output"])
        span.set_attribute("ollama.load_ms", round(reply.get("load_duration", 0) / 1e6))
    text = reply["message"]["content"].strip()
    cited = [h["source"] for h in hits if h["source"] in text]
    timings["total"] = ms(t0)
    return {"answer": text, "cited": cited, "retrieved": {h["source"]: h["score"] for h in hits},
            "tokens": tokens, "ms": timings}
