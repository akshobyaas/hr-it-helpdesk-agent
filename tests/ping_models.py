"""Check which Gemini chat models answer right now with your key.
Run:  docker compose exec app python -m tests.ping_models
"""
import os
import time
from concurrent.futures import ThreadPoolExecutor

from google import genai

MODELS = [
    "gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.7-flash", "gemini-3.8-flash",
    "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash", "gemini-2.5-flash-lite",
]

client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])


def ping(model: str) -> str:
    t0 = time.perf_counter()
    try:
        text = (client.models.generate_content(model=model, contents="Reply with just: OK").text or "").strip()
        status = f"OK   ({text[:15]!r})"
    except Exception as exc:
        msg = str(exc)
        code = next((c for c in ("503", "429", "404", "403", "400") if c in msg[:40]), type(exc).__name__)
        status = f"FAIL {code}"
    return f"{model:24s} {status:28s} {time.perf_counter() - t0:5.1f}s"


print("Checking all models in parallel (~15 s)...", flush=True)
with ThreadPoolExecutor(max_workers=len(MODELS)) as pool:
    for line in pool.map(ping, MODELS):
        print(line, flush=True)
