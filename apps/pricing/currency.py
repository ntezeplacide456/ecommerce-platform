from decimal import ROUND_HALF_UP, Decimal

CURRENCY_POLICIES = {
    "RWF": (Decimal("1"), ROUND_HALF_UP),
    "USD": (Decimal("0.01"), ROUND_HALF_UP),
    "EUR": (Decimal("0.01"), ROUND_HALF_UP),
}


def round_money(amount, currency):
    quantum, rounding = CURRENCY_POLICIES.get(currency, (Decimal("0.01"), ROUND_HALF_UP))
    return amount.quantize(quantum, rounding=rounding)
