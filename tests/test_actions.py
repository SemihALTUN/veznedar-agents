from src.actions.plan import build_plan
from src.money import tl

CARDS = [{"id": 10, "card_type": "banka", "status": "aktif"}, {"id": 11, "card_type": "kredi", "status": "aktif"}]
KMH = [{"id": 20, "kmh_limit": 30000, "balance": -2500}]


def test_tl_format():
    assert tl(12345.6) == "12.345,60 TL"


def test_freeze_named_card():
    plan = build_plan({"action": "freeze_card", "card_type": "kredi"}, CARDS, KMH)
    assert plan["ok"] and plan["target_id"] == 11 and plan["args"] == {"status": "gecici_kapali"}


def test_freeze_asks_which_card_when_ambiguous():
    plan = build_plan({"action": "freeze_card", "card_type": "unknown"}, CARDS, KMH)
    assert not plan["ok"] and "Hangi kart" in plan["message"]


def test_freeze_already_frozen():
    cards = [{"id": 11, "card_type": "kredi", "status": "gecici_kapali"}]
    assert not build_plan({"action": "freeze_card", "card_type": "kredi"}, cards, KMH)["ok"]


def test_unfreeze_frozen_card():
    cards = [{"id": 11, "card_type": "kredi", "status": "gecici_kapali"}]
    plan = build_plan({"action": "unfreeze_card", "card_type": "unknown"}, cards, KMH)
    assert plan["ok"] and plan["args"] == {"status": "aktif"}


def test_lower_kmh_limit():
    plan = build_plan({"action": "lower_kmh_limit", "new_limit": 15000}, CARDS, KMH)
    assert plan["ok"] and plan["args"] == {"new_limit": 15000.0} and "15.000,00 TL" in plan["summary"]


def test_raising_kmh_limit_is_refused():
    plan = build_plan({"action": "lower_kmh_limit", "new_limit": 50000}, CARDS, KMH)
    assert not plan["ok"] and "sadece limit düşürebilir" in plan["message"]


def test_kmh_limit_below_usage_is_refused():
    plan = build_plan({"action": "lower_kmh_limit", "new_limit": 1000}, CARDS, KMH)
    assert not plan["ok"] and "2.500,00 TL" in plan["message"]


def test_unsupported_action_lists_capabilities():
    plan = build_plan({"action": "unsupported"}, CARDS, KMH)
    assert not plan["ok"] and "KMH limitinizi düşürmek" in plan["message"]
