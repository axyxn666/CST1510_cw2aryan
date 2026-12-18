"""SQLite connection and schema helpers for the earthquake dashboard."""

import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "DATA" / "app.db"


def connect_db(db_file: str | Path = DB_FILE) -> sqlite3.Connection:
    """Open a row-aware SQLite connection, creating its parent folder if needed."""
    path = Path(db_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def initialise_db(connection: sqlite3.Connection) -> None:
    """Create the user and user-managed earthquake tables when absent."""
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL COLLATE NOCASE UNIQUE,
            password_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            event_time TEXT NOT NULL,
            place TEXT NOT NULL,
            magnitude REAL NOT NULL,
            depth_km REAL NOT NULL,
            tsunami INTEGER NOT NULL DEFAULT 0 CHECK (tsunami IN (0, 1)),
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    # Upgrade the earlier coursework table, whose hash column was named password.
    user_columns = {row["name"] for row in connection.execute("PRAGMA table_info(users)")}
    if "password_hash" not in user_columns:
        connection.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
        if "password" in user_columns:
            connection.execute("UPDATE users SET password_hash = password WHERE password_hash IS NULL")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.commit()
