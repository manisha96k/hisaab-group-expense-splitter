"""Money split calculations for Hisaab. Uses Decimal to preserve paise."""

from decimal import Decimal, InvalidOperation, ROUND_DOWN


PAISA = Decimal("0.01")


def _money(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid amount.") from None
    if not amount.is_finite():
        raise ValueError("Enter a valid amount.")
    return amount.quantize(PAISA)


def _member_ids(member_ids):
    ids = list(member_ids)
    if not ids:
        raise ValueError("Select at least one member.")
    if len(set(ids)) != len(ids):
        raise ValueError("A member can only be included once.")
    return ids


def _round_and_distribute(amount, raw_shares, ids):
    shares = {
        member_id: value.quantize(PAISA, rounding=ROUND_DOWN)
        for member_id, value in zip(ids, raw_shares)
    }
    leftover_paisa = int((amount - sum(shares.values(), Decimal("0.00"))) / PAISA)
    for member_id in ids[:leftover_paisa]:
        shares[member_id] += PAISA
    return shares


def split_equal(amount, member_ids):
    amount = _money(amount)
    ids = _member_ids(member_ids)
    if amount <= 0:
        raise ValueError("Expense amount must be more than zero.")
    each = amount / len(ids)
    return _round_and_distribute(amount, [each] * len(ids), ids)


def split_exact(amount, shares):
    amount = _money(amount)
    if amount <= 0:
        raise ValueError("Expense amount must be more than zero.")
    if not shares:
        raise ValueError("Enter each member's share.")
    ids = _member_ids(shares.keys())
    result = {member_id: _money(value) for member_id, value in shares.items()}
    if any(value < 0 for value in result.values()):
        raise ValueError("Shares cannot be negative.")
    total = sum(result.values(), Decimal("0.00"))
    if total != amount:
        difference = abs(amount - total)
        direction = "short" if total < amount else "over"
        raise ValueError(f"Shares are ₹{difference:.2f} {direction} the expense total.")
    return result


def split_percent(amount, percents):
    amount = _money(amount)
    if amount <= 0:
        raise ValueError("Expense amount must be more than zero.")
    if not percents:
        raise ValueError("Enter each member's percentage.")
    ids = _member_ids(percents.keys())
    values = [Decimal(str(value)) for value in percents.values()]
    if any(not value.is_finite() or value < 0 for value in values):
        raise ValueError("Percentages must be zero or more.")
    if sum(values, Decimal("0")) != Decimal("100"):
        raise ValueError("Percentages must add up to exactly 100.")
    raw_shares = [amount * value / Decimal("100") for value in values]
    return _round_and_distribute(amount, raw_shares, ids)
