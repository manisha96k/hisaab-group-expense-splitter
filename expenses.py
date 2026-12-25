"""Create and read group expenses."""

from datetime import date
from decimal import Decimal, InvalidOperation

from db import get_connection
from splitting import split_equal, split_exact, split_percent


ALLOWED_CATEGORIES = {"Food", "Travel", "Stay", "Shopping", "Other"}
ALLOWED_SPLITS = {"equal", "exact", "percent"}


def add_expense(group_id, paid_by, title, category, amount, split_type, split_data, expense_date=None):
    title = title.strip() if isinstance(title, str) else ""
    if not title:
        raise ValueError("Expense title is required.")
    if category not in ALLOWED_CATEGORIES:
        raise ValueError("Choose a valid category.")
    if split_type not in ALLOWED_SPLITS:
        raise ValueError("Choose equal, exact, or percent split.")
    try:
        amount = Decimal(str(amount)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid expense amount.") from None
    if not amount.is_finite() or amount <= 0:
        raise ValueError("Expense amount must be more than zero.")

    if split_type == "equal":
        shares = split_equal(amount, split_data)
    elif split_type == "exact":
        shares = split_exact(amount, split_data)
    else:
        shares = split_percent(amount, split_data)

    if expense_date is None:
        expense_date = date.today()

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT member_id FROM group_members WHERE group_id = %s AND member_id = %s",
            (group_id, paid_by),
        )
        if cursor.fetchone() is None:
            raise ValueError("The payer must belong to this group.")

        member_ids = list(shares)
        placeholders = ", ".join(["%s"] * len(member_ids))
        cursor.execute(
            f"SELECT member_id FROM group_members WHERE group_id = %s AND member_id IN ({placeholders})",
            (group_id, *member_ids),
        )
        valid_ids = {row[0] for row in cursor.fetchall()}
        if valid_ids != set(member_ids):
            raise ValueError("Every person sharing this expense must belong to the group.")

        cursor.execute(
            "INSERT INTO expenses "
            "(group_id, paid_by, title, category, amount, split_type, expense_date) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (group_id, paid_by, title, category, amount, split_type, expense_date),
        )
        expense_id = cursor.lastrowid
        cursor.executemany(
            "INSERT INTO expense_splits (expense_id, member_id, share_amount) VALUES (%s, %s, %s)",
            [(expense_id, member_id, share) for member_id, share in shares.items()],
        )
        connection.commit()
        return expense_id
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


def get_expenses(group_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT e.expense_id, e.title, e.category, e.amount, e.split_type, "
            "e.expense_date, m.member_name AS paid_by "
            "FROM expenses e JOIN members m ON m.member_id = e.paid_by "
            "WHERE e.group_id = %s ORDER BY e.expense_date, e.expense_id",
            (group_id,),
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def get_expense_shares(expense_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT s.member_id, m.member_name, s.share_amount "
            "FROM expense_splits s JOIN members m ON m.member_id = s.member_id "
            "WHERE s.expense_id = %s ORDER BY s.member_id",
            (expense_id,),
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()
