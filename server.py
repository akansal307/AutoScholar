"""Run locally:  python -m uvicorn server:app --reload --port 8000
Deploy (Render): uvicorn server:app --host 0.0.0.0 --port $PORT

Env vars: GOOGLE_API_KEY, GROQ_API_KEY, ACCESS_CODE (passcode for real runs),
          FRONTEND_ORIGIN (your deployed frontend URL, for CORS)

Events (JSON per SSE message):
  {"type": "progress", "agent": "search", "label": "..."}
  {"type": "result", "review": "...", "ranking": [...], "sources": [...], "critique": [...]}
  {"type": "error", "message": "..."}
"""
from dotenv import load_dotenv

load_dotenv()

import asyncio
import hmac
import json
import os
import queue
import re
import threading

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from Core.exceptions import AutoScholarError
from main import run_pipeline

ACCESS_CODE = os.getenv("ACCESS_CODE", "")
ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
if os.getenv("FRONTEND_ORIGIN"):
    ORIGINS.append(os.getenv("FRONTEND_ORIGIN").rstrip("/"))

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Only one real run at a time, so a public link can't drain your API quota in parallel.
run_lock = threading.Semaphore(1)

AGENTS = [
    ("planner", r"\bplanneragent\b"),
    ("search", r"\bsearchagent\b"),
    ("reader", r"\breaderagent\b"),
    ("analyst", r"\banalystagent\b"),
    ("writer", r"\bwriteragent\b"),
    ("critic", r"\bcriticagent\b"),
]


def detect_agent(label):
    text = label.lower()
    for name, pattern in AGENTS:
        if re.search(pattern, text):
            return name
    return None


def sse(payload):
    return f"data: {json.dumps(payload, default=str)}\n\n"


def code_ok(code):
    if not ACCESS_CODE:
        return True
    return hmac.compare_digest(code.encode(), ACCESS_CODE.encode())


def one_event(payload):
    async def stream():
        yield sse(payload)

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/health")
def health():
    return {"ok": True}  # ping this to wake a sleeping free instance


@app.get("/research")
async def research(topic: str, code: str = ""):
    if not code_ok(code):
        return one_event({"type": "error", "message": "Wrong or missing access code."})
    topic = topic.strip()
    if not topic or len(topic) > 200:
        return one_event({"type": "error", "message": "Topic must be 1-200 characters."})
    if not run_lock.acquire(blocking=False):
        return one_event({
            "type": "error",
            "message": "Another research run is in progress. Try again in a minute.",
        })

    events = queue.Queue()

    def on_progress(label):
        events.put({"type": "progress", "agent": detect_agent(label), "label": label})

    def worker():
        try:
            memory = run_pipeline(topic, progress_callback=on_progress)
            events.put({
                "type": "result",
                "review": memory.get("review"),
                "ranking": memory.get("ranking"),
                "sources": memory.get("writer_sources"),
                "critique": memory.get("critique"),
            })
        except AutoScholarError as error:
            events.put({"type": "error", "message": str(error)})
        except Exception as error:  # keep the stream from hanging on any failure
            events.put({"type": "error", "message": f"Unexpected error: {error}"})
        finally:
            run_lock.release()
            events.put(None)  # sentinel: stream is finished

    threading.Thread(target=worker, daemon=True).start()

    async def stream():
        while True:
            event = await asyncio.to_thread(events.get)
            if event is None:
                break
            yield sse(event)

    return StreamingResponse(stream(), media_type="text/event-stream")
