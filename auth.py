"""Simple username/password authentication with salted PBKDF2 hashes."""

import hashlib
import hmac
import secrets

from db import get_connection


def _hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000).hex()
    return f"{salt}${digest}"


def register_user(username, password):
    username = username.strip()
    if len(username) < 3:
        raise ValueError("Username must have at least 3 characters.")
    if len(password) < 8:
        raise ValueError("Password must have at least 8 characters.")
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)", (username, _hash_password(password)))
        connection.commit()
        return cursor.lastrowid
    except Exception as exc:
        connection.rollback()
        if getattr(exc, "errno", None) == 1062:
            raise ValueError("That username is already taken.") from None
        raise
    finally:
        cursor.close()
        connection.close()


def authenticate_user(username, password):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT user_id, username, password_hash FROM users WHERE username = %s", (username.strip(),))
        user = cursor.fetchone()
    finally:
        cursor.close()
        connection.close()
    if not user:
        return None
    salt, stored_digest = user["password_hash"].split("$", 1)
    supplied_digest = _hash_password(password, salt).split("$", 1)[1]
    return {"user_id": user["user_id"], "username": user["username"]} if hmac.compare_digest(stored_digest, supplied_digest) else None
