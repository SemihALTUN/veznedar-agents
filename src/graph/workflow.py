"""LangGraph workflow: supervisor -> specialist agent(s) -> streamed answer.

    router ─┬─ data ─────────► sql_agent ─────────────► respond
            ├─ contract ─────► contract_agent ────────► respond
            ├─ both ─────────► sql_agent ► contract_agent ► respond
            ├─ action ───────► action_plan ► approval ► action_execute ► respond
            └─ other_customer / out_of_scope ─────────► respond

`approval` pauses the graph (interrupt) until the customer approves or rejects the plan.
"""
from typing import Any, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from src import llm
from src.actions import agent as actions
from src.contract_client import ask_contracts
from src.graph.router import route
from src.sql_agent.agent import answer_prompt, query_data

OTHER_CUSTOMER = "Güvenlik nedeniyle yalnızca kendi hesaplarınız ve kartlarınız hakkında bilgi verebilirim."
OUT_OF_SCOPE = ("Ben bir bankacılık asistanıyım. Hesaplarınız, kartlarınız, harcamalarınız ve banka "
                "sözleşmeleri hakkında yardımcı olabilirim.")
SQL_FAILED = "Bu soruyu hesap verilerinizden güvenli bir şekilde cevaplayamadım. Soruyu biraz farklı sorabilir misiniz?"

BOTH_PROMPT = """Answer the customer's question in Turkish in two to four sentences.
Use the account data for the personal part and the contract answer for the rule. Do not invent numbers.
Keep the [n] citation numbers from the contract answer where you use it.

Question: {question}
Account data columns: {columns}
Account data rows: {rows}
Contract answer: {contract}"""


class State(TypedDict, total=False):
    question: str
    customer_id: int
    route: str
    data: dict[str, Any]
    contract: dict[str, Any]
    plan: dict[str, Any]
    approved: bool
    answer: str


def router_node(state: State) -> State:
    return {"route": route(state["question"])}


def sql_node(state: State) -> State:
    return {"data": query_data(state["question"], state["customer_id"])}


def contract_node(state: State) -> State:
    return {"contract": ask_contracts(state["question"])}


def action_plan_node(state: State) -> State:
    return {"plan": actions.prepare(state["question"], state["customer_id"])}


def approval_node(state: State) -> State:
    # Pauses here; resumes with Command(resume={"approved": bool}). Nothing has changed yet.
    decision = interrupt({"summary": state["plan"]["summary"], "action": state["plan"]["action"]})
    return {"approved": bool(decision.get("approved"))}


def action_execute_node(state: State) -> State:
    if not state.get("approved"):
        return {"answer": "İşlem iptal edildi, hesabınızda hiçbir değişiklik yapılmadı."}
    return {"answer": actions.execute(state["plan"], state["customer_id"])}


def respond_node(state: State) -> State:
    """Write the final answer. LLM answers are streamed token by token to the client."""
    writer = get_stream_writer()

    def emit(text: str) -> State:
        writer({"token": text})
        return {"answer": text}

    r = state["route"]
    if r == "other_customer":
        return emit(OTHER_CUSTOMER)
    if r == "out_of_scope":
        return emit(OUT_OF_SCOPE)
    if r == "action":
        return emit(state.get("answer") or state["plan"]["message"])
    if r == "contract":
        return emit(state["contract"]["answer"])

    data = state["data"]
    if not data["ok"]:
        return emit(SQL_FAILED)
    if r == "data":
        prompt = answer_prompt(state["question"], data["columns"], data["rows"])
    else:  # both
        prompt = BOTH_PROMPT.format(question=state["question"], columns=data["columns"],
                                    rows=data["rows"][:30], contract=state["contract"]["answer"])
    parts = []
    for token in llm.stream(prompt):
        parts.append(token)
        writer({"token": token})
    return {"answer": "".join(parts).strip()}


def _after_router(state: State) -> str:
    return {"data": "sql_agent", "both": "sql_agent", "contract": "contract_agent",
            "action": "action_plan"}.get(state["route"], "respond")


def _after_sql(state: State) -> str:
    return "contract_agent" if state["route"] == "both" else "respond"


def _after_plan(state: State) -> str:
    return "approval" if state["plan"]["ok"] else "respond"


def build_graph():
    graph = StateGraph(State)
    graph.add_node("router", router_node)
    graph.add_node("sql_agent", sql_node)
    graph.add_node("contract_agent", contract_node)
    graph.add_node("action_plan", action_plan_node)
    graph.add_node("approval", approval_node)
    graph.add_node("action_execute", action_execute_node)
    graph.add_node("respond", respond_node)

    graph.add_edge(START, "router")
    graph.add_conditional_edges("router", _after_router, ["sql_agent", "contract_agent", "action_plan", "respond"])
    graph.add_conditional_edges("sql_agent", _after_sql, ["contract_agent", "respond"])
    graph.add_edge("contract_agent", "respond")
    graph.add_conditional_edges("action_plan", _after_plan, ["approval", "respond"])
    graph.add_edge("approval", "action_execute")
    graph.add_edge("action_execute", "respond")
    graph.add_edge("respond", END)
    # In-memory checkpoints keep paused conversations until approval; a database saver would survive restarts.
    return graph.compile(checkpointer=InMemorySaver())
