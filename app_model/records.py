"""CRUD operations for earthquake records owned by a signed-in user."""

import sqlite3


def create_record(connection: sqlite3.Connection, owner_id: int, event_time: str,
                  place: str, magnitude: float, depth_km: float,
                  tsunami: bool, notes: str = "") -> int:
    cursor = connection.execute(
        """INSERT INTO records
           (owner_id, event_time, place, magnitude, depth_km, tsunami, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (owner_id, event_time, place.strip(), magnitude, depth_km, int(tsunami), notes.strip()),
    )
    connection.commit()
    return int(cursor.lastrowid)


def get_records(connection: sqlite3.Connection, owner_id: int):
    """Read only the records belonging to this user."""
    return connection.execute(
        "SELECT * FROM records WHERE owner_id = ? ORDER BY event_time DESC, id DESC",
        (owner_id,),
    ).fetchall()


def update_record(connection: sqlite3.Connection, record_id: int, owner_id: int,
                  event_time: str, place: str, magnitude: float,
                  depth_km: float, tsunami: bool, notes: str = "") -> bool:
    cursor = connection.execute(
        """UPDATE records SET event_time = ?, place = ?, magnitude = ?,
           depth_km = ?, tsunami = ?, notes = ? WHERE id = ? AND owner_id = ?""",
        (event_time, place.strip(), magnitude, depth_km, int(tsunami), notes.strip(),
         record_id, owner_id),
    )
    connection.commit()
    return cursor.rowcount == 1


def delete_record(connection: sqlite3.Connection, record_id: int, owner_id: int) -> bool:
    cursor = connection.execute(
        "DELETE FROM records WHERE id = ? AND owner_id = ?", (record_id, owner_id)
    )
    connection.commit()
    return cursor.rowcount == 1
