"""Ask the Text-to-SQL agent from the terminal.

    python scripts/ask_sql.py "Geçen ay markete ne kadar harcadım?"
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import DEMO_CUSTOMER_ID  # noqa: E402
from src.sql_agent.agent import answer_with_sql  # noqa: E402


def main() -> None:
    question = " ".join(sys.argv[1:]) or "Geçen ay markete ne kadar harcadım?"
    result = answer_with_sql(question, DEMO_CUSTOMER_ID)

    print(f"\n{question}\n{result['answer']}\n")
    for i, attempt in enumerate(result["attempts"], 1):
        status = "ok" if attempt["error"] is None else f"error: {attempt['error']}"
        print(f"  attempt {i} ({status})\n    {attempt['sql']}")
    if result["rows"]:
        print(f"\n  {result['columns']}")
        for row in result["rows"][:10]:
            print(f"  {row}")
    print(f"\n({result['latency_ms'] / 1000:.1f}s)")


if __name__ == "__main__":
    main()
