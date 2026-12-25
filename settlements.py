"""Record real payments between members of a group."""

from datetime import date
from decimal import Decimal, InvalidOperation

from balances import get_balances
from db import get_connection


def record_settlement(group_id, paid_by, paid_to, amount, settled_on=None):
    if paid_by == paid_to:
        raise ValueError("Payer and receiver must be different members.")
    try:
        amount = Decimal(str(amount)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid payment amount.") from None
    if not amount.is_finite() or amount <= 0:
        raise ValueError("Payment amount must be more than zero.")

    balances = get_balances(group_id)
    by_id = {row["member_id"]: row["balance"] for row in balances}
    if paid_by not in by_id or paid_to not in by_id:
        raise ValueError("Both people must belong to the group.")
    if by_id[paid_by] >= 0:
        raise ValueError("This payer does not owe money in the group.")
    if by_id[paid_to] <= 0:
        raise ValueError("This receiver is not owed money in the group.")
    if amount > -by_id[paid_by] or amount > by_id[paid_to]:
        raise ValueError("Payment is greater than the amount owed or due.")

    if settled_on is None:
        settled_on = date.today()

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "INSERT INTO settlements (group_id, paid_by, paid_to, amount, settled_on) "
            "VALUES (%s, %s, %s, %s, %s)",
            (group_id, paid_by, paid_to, amount, settled_on),
        )
        settlement_id = cursor.lastrowid
        connection.commit()
        return settlement_id
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


def get_settlements(group_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT s.settlement_id, payer.member_name AS paid_by, "
            "receiver.member_name AS paid_to, s.amount, s.settled_on "
            "FROM settlements s "
            "JOIN members payer ON payer.member_id = s.paid_by "
            "JOIN members receiver ON receiver.member_id = s.paid_to "
            "WHERE s.group_id = %s ORDER BY s.settled_on, s.settlement_id",
            (group_id,),
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()
