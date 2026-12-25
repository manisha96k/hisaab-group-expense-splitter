"""Group balances and greedy settle-up suggestions."""

from decimal import Decimal

from db import get_connection


ZERO = Decimal("0.00")


def get_balances(group_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT gm.member_id, m.member_name, "
            "COALESCE((SELECT SUM(e.amount) FROM expenses e "
            "WHERE e.group_id = gm.group_id AND e.paid_by = gm.member_id), 0) AS paid, "
            "COALESCE((SELECT SUM(es.share_amount) FROM expense_splits es "
            "JOIN expenses e2 ON e2.expense_id = es.expense_id "
            "WHERE e2.group_id = gm.group_id AND es.member_id = gm.member_id), 0) AS share, "
            "COALESCE((SELECT SUM(s.amount) FROM settlements s "
            "WHERE s.group_id = gm.group_id AND s.paid_by = gm.member_id), 0) AS settlement_paid, "
            "COALESCE((SELECT SUM(s.amount) FROM settlements s "
            "WHERE s.group_id = gm.group_id AND s.paid_to = gm.member_id), 0) AS settlement_received "
            "FROM group_members gm JOIN members m ON m.member_id = gm.member_id "
            "WHERE gm.group_id = %s ORDER BY gm.member_id",
            (group_id,),
        )
        rows = cursor.fetchall()
        balances = []
        for row in rows:
            paid = Decimal(row["paid"])
            share = Decimal(row["share"])
            settled_paid = Decimal(row["settlement_paid"])
            settled_received = Decimal(row["settlement_received"])
            balance = paid - share + settled_paid - settled_received
            balances.append({
                "member_id": row["member_id"],
                "member_name": row["member_name"],
                "paid": paid,
                "share": share,
                "balance": balance.quantize(Decimal("0.01")),
            })

        total = sum((item["balance"] for item in balances), ZERO)
        if total != ZERO:
            raise ValueError(f"Balances do not add up to zero (difference ₹{total:.2f}).")
        return balances
    finally:
        cursor.close()
        connection.close()


def simplify_debts(balances):
    creditors = [
        [item["member_id"], item.get("member_name"), item["balance"]]
        for item in balances if item["balance"] > ZERO
    ]
    debtors = [
        [item["member_id"], item.get("member_name"), -item["balance"]]
        for item in balances if item["balance"] < ZERO
    ]
    creditors.sort(key=lambda item: item[2], reverse=True)
    debtors.sort(key=lambda item: item[2], reverse=True)

    payments = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        amount = min(debtors[i][2], creditors[j][2]).quantize(Decimal("0.01"))
        payment = {"from": debtors[i][0], "to": creditors[j][0], "amount": amount}
        if debtors[i][1] is not None:
            payment["from_name"] = debtors[i][1]
        if creditors[j][1] is not None:
            payment["to_name"] = creditors[j][1]
        payments.append(payment)
        debtors[i][2] -= amount
        creditors[j][2] -= amount
        if debtors[i][2] == ZERO:
            i += 1
        if creditors[j][2] == ZERO:
            j += 1
    return payments


def get_settle_up(group_id):
    return simplify_debts(get_balances(group_id))
