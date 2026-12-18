"""Turn an action request into a concrete, checkable plan (pure logic, no I/O)."""
from src.money import tl

SUPPORTED = "kartınızı geçici olarak kapatmak, tekrar açmak ve KMH limitinizi düşürmek"
CARD_NAMES = {"kredi": "kredi kartınızı", "banka": "banka kartınızı"}


def _pick_card(cards: list[dict], card_type: str) -> tuple[dict | None, str | None]:
    if card_type in CARD_NAMES:
        matches = [c for c in cards if c["card_type"] == card_type]
        if not matches:
            return None, f"Adınıza kayıtlı bir {card_type} kartı bulunmuyor."
        return matches[0], None
    if len(cards) == 1:
        return cards[0], None
    return None, "Hangi kartınız için işlem yapmak istiyorsunuz: kredi kartı mı, banka kartı mı?"


def build_plan(intent: dict, cards: list[dict], kmh_accounts: list[dict]) -> dict:
    """Return {"ok": True, action, target_id, args, summary} or {"ok": False, message}."""
    action = intent.get("action")

    if action in ("freeze_card", "unfreeze_card"):
        card, problem = _pick_card(cards, intent.get("card_type", "unknown"))
        if problem:
            return {"ok": False, "message": problem}
        name = CARD_NAMES[card["card_type"]]
        if action == "freeze_card":
            if card["status"] == "gecici_kapali":
                return {"ok": False, "message": f"{name.capitalize()} zaten geçici olarak kapalı."}
            return {
                "ok": True, "action": action, "target_id": card["id"], "args": {"status": "gecici_kapali"},
                "summary": f"{name.capitalize()} geçici olarak kullanıma kapatacağım. "
                           "Siz tekrar açana kadar kart ile alışveriş ve nakit çekim yapılamaz.",
            }
        if card["status"] == "aktif":
            return {"ok": False, "message": f"{name.capitalize()} zaten kullanıma açık."}
        return {
            "ok": True, "action": action, "target_id": card["id"], "args": {"status": "aktif"},
            "summary": f"{name.capitalize()} tekrar kullanıma açacağım.",
        }

    if action == "lower_kmh_limit":
        if not kmh_accounts:
            return {"ok": False, "message": "Adınıza kayıtlı bir kredili mevduat hesabı (KMH) bulunmuyor."}
        account = kmh_accounts[0]
        new_limit = intent.get("new_limit")
        current = float(account["kmh_limit"])
        used = max(-float(account["balance"]), 0.0)
        if new_limit is None:
            return {"ok": False, "message": f"KMH limitiniz şu an {tl(current)}. Yeni limitin ne kadar olmasını istersiniz?"}
        if new_limit >= current:
            return {"ok": False, "message": f"Limit artırımı kredi değerlendirmesi gerektirdiği için bu asistan sadece "
                                            f"limit düşürebilir. Mevcut limitiniz {tl(current)}."}
        if new_limit < used:
            return {"ok": False, "message": f"Yeni limit, şu an kullandığınız {tl(used)} tutarın altında olamaz."}
        return {
            "ok": True, "action": action, "target_id": account["id"], "args": {"new_limit": float(new_limit)},
            "summary": f"KMH limitinizi {tl(current)} tutarından {tl(new_limit)} tutarına düşüreceğim.",
        }

    return {"ok": False, "message": f"Bu işlemi yapamıyorum. Şu an yapabileceklerim: {SUPPORTED}."}
