"""ask.py: ask the API one question and print the token counts, the model time and the answer.
Like load.py, it first unloads the chat model (which empties Ollama's prompt cache) and sends one
warm-up question, so the answer does not depend on what was asked before."""
import sys, time
import httpx
from lab import OLLAMA, CHAT_MODEL

for _ in range(30):  # after a restart, wait up to 30 s for the API to answer
    try:
        httpx.get("http://localhost:8000/healthz")
        break
    except httpx.TransportError:
        time.sleep(1)
httpx.post(f"{OLLAMA}/api/generate", json={"model": CHAT_MODEL, "keep_alive": 0}, timeout=60)
while any(m["name"] == CHAT_MODEL for m in httpx.get(f"{OLLAMA}/api/ps").json()["models"]):
    time.sleep(0.5)
httpx.post("http://localhost:8000/ask", json={"question": "Which runbooks are there?"}, timeout=300)
body = httpx.post("http://localhost:8000/ask", json={"question": sys.argv[1]}, timeout=300).json()
print(f"tokens in {body['tokens']['input']}, out {body['tokens']['output']}, model {body['ms']['generate']} ms")
print(body["answer"])
