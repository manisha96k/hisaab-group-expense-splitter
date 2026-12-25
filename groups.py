"""Create members and groups and manage group membership."""

import re

from db import get_connection


def add_member(name, phone):
    name = name.strip() if isinstance(name, str) else ""
    phone = str(phone).strip()
    if not name:
        raise ValueError("Member name is required.")
    if not re.fullmatch(r"[6-9]\d{9}", phone):
        raise ValueError("Enter a valid 10-digit Indian mobile number.")

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("INSERT INTO members (member_name, phone) VALUES (%s, %s)", (name, phone))
        connection.commit()
        return cursor.lastrowid
    except Exception as exc:
        connection.rollback()
        if getattr(exc, "errno", None) == 1062:
            raise ValueError("That phone number is already registered.") from None
        raise
    finally:
        cursor.close()
        connection.close()


def create_group(group_name):
    group_name = group_name.strip() if isinstance(group_name, str) else ""
    if not group_name:
        raise ValueError("Group name is required.")
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("INSERT INTO expense_groups (group_name) VALUES (%s)", (group_name,))
        connection.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        connection.close()


def add_member_to_group(group_id, member_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "INSERT INTO group_members (group_id, member_id) VALUES (%s, %s)",
            (group_id, member_id),
        )
        connection.commit()
    except Exception as exc:
        connection.rollback()
        if getattr(exc, "errno", None) == 1062:
            raise ValueError("This member is already in the group.") from None
        if getattr(exc, "errno", None) == 1452:
            raise ValueError("Group or member was not found.") from None
        raise
    finally:
        cursor.close()
        connection.close()


def get_group_members(group_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT m.member_id, m.member_name, m.phone FROM group_members gm "
            "JOIN members m ON m.member_id = gm.member_id "
            "WHERE gm.group_id = %s ORDER BY m.member_name",
            (group_id,),
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def is_member(group_id, member_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT 1 FROM group_members WHERE group_id = %s AND member_id = %s",
            (group_id, member_id),
        )
        return cursor.fetchone() is not None
    finally:
        cursor.close()
        connection.close()


def get_all_groups():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT group_id, group_name FROM expense_groups ORDER BY group_name")
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()
