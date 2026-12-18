"""Compatibility imports for the earlier coursework authentication module."""

from sqlite3 import Connection

from .db import connect_db, initialise_db
from .schema import hash_password, is_valid_password, login_user, register_user


def create_user_table(connection: Connection) -> None:
    """Create all application tables using the current schema initialiser."""
    initialise_db(connection)


def add_user_to_db(connection: Connection, username: str, hashed_password: str) -> None:
    """Store a pre-hashed password, including in the legacy table layout."""
    columns = {row["name"] for row in connection.execute("PRAGMA table_info(users)")}
    if "password" in columns:
        connection.execute(
            "INSERT INTO users (username, password, password_hash) VALUES (?, ?, ?)",
            (username, hashed_password, hashed_password),
        )
    else:
        connection.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, hashed_password),
        )
    connection.commit()


def get_user_from_db(connection: Connection, username: str):
    """Find a user by username using a parameterised query."""
    return connection.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
