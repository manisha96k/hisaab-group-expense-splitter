"""Insert the Goa Trip demo data once."""

from db import get_connection


DEMO_MEMBERS = [
    ("Rohan", "9000000001"),
    ("Sneha", "9000000002"),
    ("Amit", "9000000003"),
    ("Priya", "9000000004"),
]


def seed_goa_trip():
    connection = get_connection()
    cursor = connection.cursor()
    try:
        connection.start_transaction()

        for name, phone in DEMO_MEMBERS:
            cursor.execute(
                "INSERT INTO members (member_name, phone) VALUES (%s, %s) "
                "ON DUPLICATE KEY UPDATE member_name = VALUES(member_name)",
                (name, phone),
            )

        cursor.execute(
            "INSERT INTO expense_groups (group_name) "
            "SELECT %s WHERE NOT EXISTS "
            "(SELECT 1 FROM expense_groups WHERE group_name = %s)",
            ("Goa Trip", "Goa Trip"),
        )
        cursor.execute(
            "SELECT group_id FROM expense_groups WHERE group_name = %s ORDER BY group_id LIMIT 1",
            ("Goa Trip",),
        )
        group_id = cursor.fetchone()[0]

        for _, phone in DEMO_MEMBERS:
            cursor.execute("SELECT member_id FROM members WHERE phone = %s", (phone,))
            member_id = cursor.fetchone()[0]
            cursor.execute(
                "INSERT IGNORE INTO group_members (group_id, member_id) VALUES (%s, %s)",
                (group_id, member_id),
            )

        connection.commit()
        print("Goa Trip demo data is ready.")
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    seed_goa_trip()
