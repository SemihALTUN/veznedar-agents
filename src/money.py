def tl(amount: float) -> str:
    """12345.6 -> '12.345,60 TL' (Turkish number format)."""
    text = f"{amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{text} TL"
