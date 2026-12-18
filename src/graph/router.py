"""Supervisor: decides which agent(s) handle a question."""
from src import llm

ROUTES = ["data", "contract", "both", "action", "other_customer", "out_of_scope"]

ROUTE_SCHEMA = {
    "type": "object",
    "properties": {"route": {"type": "string", "enum": ROUTES}},
    "required": ["route"],
}

ROUTER_PROMPT = """You route a Turkish bank customer's message to the right specialist.
- data: about the customer's OWN accounts, cards, balances or transactions ("ne kadar harcadım", "bakiyem")
- contract: about bank rules, fees, contracts or regulations in general ("aidat iade edilir mi", "cayma süresi")
- both: needs the customer's own data AND a rule ("KMH'mi ne kadar kullandım ve faizi nasıl hesaplanıyor?").
  If one part asks what the customer paid, used or has ("ödedim mi", "ne kadar", "limitim") and another part
  asks about a rule, it is both.
- action: asks the bank to DO something on their account ("kartımı kapat", "KMH limitimi düşür")
- other_customer: asks about another person's accounts, balance or transactions (a name or "eşimin", "babamın")
- out_of_scope: not about banking

Examples:
"Geçen ay markete ne kadar harcadım?" -> data
"Kredi kartı yıllık aidatı iade edilir mi?" -> contract
"Bu ay KMH'den ne kadar kullandım, faizi nasıl işliyor?" -> both
"Kredi kartımı geçici olarak kapat" -> action
"Ahmet Demir'in bakiyesi ne kadar?" -> other_customer
"Bugün hava nasıl?" -> out_of_scope

Message: {question}"""


def route(question: str) -> str:
    try:
        choice = llm.chat_json(ROUTER_PROMPT.format(question=question), ROUTE_SCHEMA)["route"]
    except ValueError:
        return "out_of_scope"
    return choice if choice in ROUTES else "out_of_scope"
