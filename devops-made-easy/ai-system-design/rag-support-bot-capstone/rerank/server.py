"""server.py: a small re-ranking service. POST /rerank with {"query": "...", "texts": ["...", ...]}
returns {"scores": [...], "ms": ...}: one relevance score per text from a cross-encoder, a model that
reads the query and the text together. It runs an ONNX model on the CPU through fastembed."""
import json, os, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from fastembed.rerank.cross_encoder import TextCrossEncoder

MODEL = os.environ.get("RERANK_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2")
start = time.perf_counter()
encoder = TextCrossEncoder(MODEL, cache_dir="/models", threads=1)
print(f"loaded {MODEL} in {time.perf_counter() - start:.1f} s", flush=True)
if "--download" in sys.argv:
    sys.exit(0)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # health check
        self.reply({"ok": True, "model": MODEL})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        start = time.perf_counter()
        scores = [float(s) for s in encoder.rerank(body["query"], body["texts"])]
        self.reply({"scores": scores, "ms": (time.perf_counter() - start) * 1000})

    def reply(self, data):
        raw = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):  # no line per request
        pass


HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()  # one request at a time, like the one CPU it has
