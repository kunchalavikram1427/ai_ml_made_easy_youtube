"""fresh.py: put the stack in the same state before every measured run. It unloads every chat
model (which empties Ollama's prompt cache), empties the semantic cache, then loads the models the
app uses with an empty prompt, so no request pays for a cold start and no cache holds anything."""
import os, time
import httpx
import semcache
from lab import CHAT_MODEL, EMBED_MODEL, OLLAMA

ps = lambda: [m["name"] for m in httpx.get(f"{OLLAMA}/api/ps").json()["models"] if not m["name"].startswith(EMBED_MODEL)]
unloaded = ps()
for name in unloaded:
    httpx.post(f"{OLLAMA}/api/generate", json={"model": name, "keep_alive": 0}, timeout=60)
while ps():
    time.sleep(0.5)
semcache.reset()
models = sorted({CHAT_MODEL, os.environ.get("ROUTER_MODEL", "off"), os.environ.get("FALLBACK_MODEL", "")} - {"off", ""})
for name in models:
    httpx.post(f"{OLLAMA}/api/generate", json={"model": name}, timeout=300)  # load it, generate nothing
print(f"unloaded {', '.join(unloaded) or 'nothing'}; semantic cache emptied; loaded {', '.join(models)}")
