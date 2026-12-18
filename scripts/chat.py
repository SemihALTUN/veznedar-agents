"""Chat with Veznedar Agents in the terminal (same graph as the API).

    python scripts/chat.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import DEMO_CUSTOMER_ID  # noqa: E402
from src.graph import events  # noqa: E402
from src.graph.workflow import build_graph  # noqa: E402


def show(stream) -> tuple[str | None, bool]:
    """Print events; return (thread_id, waiting_for_approval)."""
    thread_id = None
    for event in stream:
        kind = event["type"]
        if kind == "thread":
            thread_id = event["thread_id"]
        elif kind == "step":
            extra = f" -> {event['route']}" if "route" in event else ""
            print(f"  · {event['label']}{extra}")
            if event["node"] == "respond":
                print()
        elif kind == "token":
            print(event["text"], end="", flush=True)
        elif kind == "approval":
            print(f"\n  ⚠ {event['summary']}")
            return event["thread_id"], True
        elif kind == "done":
            if event["sql"]:
                print(f"\n\n  SQL: {event['sql']}")
            for s in event["sources"]:
                print(f"  [{s['id']}] {s['bank']} · {s['document']} · s.{s['page']}")
            print(f"  ({event['latency_ms'] / 1000:.1f}s)")
    return thread_id, False


def main() -> None:
    graph = build_graph()
    thread_id = None
    print("Veznedar Agents — çıkmak için boş satır\n")
    while question := input("\nSiz: ").strip():
        print()
        thread_id, waiting = show(events.start(graph, question, DEMO_CUSTOMER_ID, thread_id))
        while waiting:
            approved = input("  Onaylıyor musunuz? (e/h): ").strip().lower().startswith("e")
            _, waiting = show(events.resume(graph, thread_id, approved))


if __name__ == "__main__":
    main()
