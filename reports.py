"""Summary reports for a Hisaab group."""

from db import get_connection


def _fetch_all(query, params):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(query, params)
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def total_spending(group_id):
    rows = _fetch_all(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM expenses WHERE group_id = %s",
        (group_id,),
    )
    return rows[0]["total"]


def spending_by_category(group_id):
    return _fetch_all(
        "SELECT category, SUM(amount) AS total FROM expenses "
        "WHERE group_id = %s GROUP BY category ORDER BY category",
        (group_id,),
    )


def member_paid_and_share(group_id):
    return _fetch_all(
        "SELECT gm.member_id, m.member_name, "
        "COALESCE((SELECT SUM(e.amount) FROM expenses e "
        "WHERE e.group_id = gm.group_id AND e.paid_by = gm.member_id), 0) AS paid, "
        "COALESCE((SELECT SUM(es.share_amount) FROM expense_splits es "
        "JOIN expenses e2 ON e2.expense_id = es.expense_id "
        "WHERE e2.group_id = gm.group_id AND es.member_id = gm.member_id), 0) AS share "
        "FROM group_members gm JOIN members m ON m.member_id = gm.member_id "
        "WHERE gm.group_id = %s ORDER BY gm.member_id",
        (group_id,),
    )


def biggest_expenses(group_id):
    return _fetch_all(
        "SELECT e.expense_id, e.title, e.category, e.amount, e.expense_date, "
        "m.member_name AS paid_by FROM expenses e "
        "JOIN members m ON m.member_id = e.paid_by "
        "WHERE e.group_id = %s ORDER BY e.amount DESC LIMIT 3",
        (group_id,),
    )


def spending_by_day(group_id):
    return _fetch_all(
        "SELECT expense_date, SUM(amount) AS total FROM expenses "
        "WHERE group_id = %s GROUP BY expense_date ORDER BY expense_date",
        (group_id,),
    )
