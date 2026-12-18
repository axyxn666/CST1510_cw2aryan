"""Authentication helpers using bcrypt and parameterised SQLite queries."""

import sqlite3

import bcrypt


def hash_password(password: str) -> str:
    """Hash a password; bcrypt embeds its randomly generated salt in the result."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def is_valid_password(password: str, password_hash: str) -> bool:
    """Check a candidate password without storing or comparing plain text."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def register_user(connection: sqlite3.Connection, username: str, password: str) -> tuple[bool, str]:
    """Create a user and return (success, message)."""
    username = username.strip()
    if len(username) < 3 or len(username) > 40:
        return False, "Username must be between 3 and 40 characters."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password.encode("utf-8")) > 72:
        return False, "Password must be no more than 72 bytes for bcrypt."
    password_hash = hash_password(password)
    try:
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(users)")}
        if "password" in columns:
            # Older coursework databases require this legacy column. It receives
            # the same bcrypt hash, never the submitted plain-text password.
            connection.execute(
                "INSERT INTO users (username, password, password_hash) VALUES (?, ?, ?)",
                (username, password_hash, password_hash),
            )
        else:
            connection.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash),
            )
        connection.commit()
    except sqlite3.IntegrityError:
        return False, "That username is already registered."
    return True, "Account created. You can now sign in."


def login_user(connection: sqlite3.Connection, username: str, password: str):
    """Return the matching user row after checking its bcrypt hash, or None."""
    user = connection.execute(
        "SELECT id, username, password_hash FROM users WHERE username = ?",
        (username.strip(),),
    ).fetchone()
    if user and is_valid_password(password, user["password_hash"]):
        return user
    return None
