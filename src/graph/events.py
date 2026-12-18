"""Run the graph and turn its progress into simple events for the API and the terminal."""
import time
import uuid
from collections.abc import Iterator

from langgraph.types import Command

STEP_LABELS = {
    "router": "Soru yönlendiriliyor",
    "sql_agent": "Hesap verileriniz sorgulanıyor",
    "contract_agent": "Sözleşmelerde aranıyor",
    "action_plan": "İşlem hazırlanıyor",
    "approval": "Kararınız alındı",
    "action_execute": "İşlem uygulanıyor",
    "respond": "Cevap yazılıyor",
}


def _result(values: dict, started: float) -> dict:
    data, contract = values.get("data") or {}, values.get("contract") or {}
    return {
        "type": "done",
        "answer": values.get("answer", ""),
        "route": values.get("route"),
        "sql": data.get("sql"),
        "columns": data.get("columns", []),
        "rows": data.get("rows", [])[:50],
        "sources": contract.get("sources", []),
        "latency_ms": int((time.time() - started) * 1000),
    }


def run(graph, thread_id: str, payload) -> Iterator[dict]:
    """Stream events: route, step, token, approval (pauses) or done."""
    started = time.time()
    config = {"configurable": {"thread_id": thread_id}}
    writing = False
    for mode, chunk in graph.stream(payload, config, stream_mode=["updates", "custom"]):
        if mode == "custom":
            if not writing:  # announce the answer before its first token, not after it
                writing = True
                yield {"type": "step", "node": "respond", "label": STEP_LABELS["respond"]}
            yield {"type": "token", "text": chunk["token"]}
            continue
        for node, update in chunk.items():
            if node == "respond":
                continue
            if node == "__interrupt__":
                yield {"type": "approval", "thread_id": thread_id, **update[0].value}
                return
            event = {"type": "step", "node": node, "label": STEP_LABELS.get(node, node)}
            if node == "router" and update:
                event["route"] = update["route"]
            yield event
    yield _result(graph.get_state(config).values, started)


def start(graph, question: str, customer_id: int, thread_id: str | None = None) -> Iterator[dict]:
    thread_id = thread_id or str(uuid.uuid4())
    yield {"type": "thread", "thread_id": thread_id}
    # Clear the previous turn's fields so nothing leaks into this one.
    fresh = {"question": question, "customer_id": customer_id,
             "data": None, "contract": None, "plan": None, "approved": None, "answer": None}
    yield from run(graph, thread_id, fresh)


def resume(graph, thread_id: str, approved: bool) -> Iterator[dict]:
    yield from run(graph, thread_id, Command(resume={"approved": approved}))
