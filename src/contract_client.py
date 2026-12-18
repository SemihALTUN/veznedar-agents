"""Contract agent: asks the BankRAG service, which answers from bank contracts with citations."""
import httpx

from src.config import BANKRAG_URL

UNAVAILABLE = "Sözleşme servisine şu an ulaşılamıyor, bu soruyu daha sonra tekrar deneyebilirsiniz."


def ask_contracts(question: str) -> dict:
    try:
        response = httpx.post(f"{BANKRAG_URL}/ask", json={"question": question}, timeout=180)
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPError:
        return {"ok": False, "answer": UNAVAILABLE, "sources": [], "confident": False}
    answer = data["answer"].strip()
    if answer.startswith(question):  # the model sometimes repeats the question first
        answer = answer[len(question):].strip()
    return {
        "ok": True,
        "answer": answer,
        "confident": data.get("confident", False),
        "sources": [
            {"id": s["id"], "bank": s["bank"], "document": s["document"], "page": s["page"], "article": s.get("article")}
            for s in data.get("sources", [])
            if s["id"] in data.get("cited", [])
        ],
    }
