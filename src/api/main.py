"""HTTP API. Answers stream as Server-Sent Events so the UI can show progress and tokens live."""
import json
from collections.abc import Iterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.config import DEMO_CUSTOMER_ID
from src.graph import events
from src.graph.workflow import build_graph

app = FastAPI(title="Veznedar Agents", version="0.2.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])
graph = build_graph()


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    thread_id: str | None = None


class ResumeRequest(BaseModel):
    thread_id: str
    approved: bool


def _sse(stream: Iterator[dict]) -> StreamingResponse:
    def body():
        try:
            for event in stream:
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as exc:  # report backend failures to the client instead of cutting the stream
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)}, ensure_ascii=False)}\n\n"
    return StreamingResponse(body(), media_type="text/event-stream")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/chat")
def chat(request: ChatRequest) -> StreamingResponse:
    # Demo: one fixed customer. In a real bank this comes from the authenticated session.
    return _sse(events.start(graph, request.question, DEMO_CUSTOMER_ID, request.thread_id))


@app.post("/chat/resume")
def resume(request: ResumeRequest) -> StreamingResponse:
    return _sse(events.resume(graph, request.thread_id, request.approved))
