"""Unit tests for authentication and per-user SQLite record operations."""

import tempfile
import sqlite3
import unittest
from pathlib import Path

from app_model.db import connect_db, initialise_db
from app_model.records import create_record, delete_record, get_records, update_record
from app_model.schema import hash_password, is_valid_password, login_user, register_user


class AppModelTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.connection = connect_db(Path(self.temp_dir.name) / "test.db")
        initialise_db(self.connection)

    def tearDown(self):
        self.connection.close()
        self.temp_dir.cleanup()

    def register(self, username="tester", password="correct horse battery"):
        return register_user(self.connection, username, password)

    def test_password_is_hashed(self):
        self.assertNotEqual(hash_password("a password"), "a password")

    def test_bcrypt_accepts_correct_password(self):
        hashed = hash_password("a password")
        self.assertTrue(is_valid_password("a password", hashed))

    def test_bcrypt_rejects_wrong_password(self):
        self.assertFalse(is_valid_password("wrong", hash_password("right")))

    def test_registration_stores_hash_not_plain_password(self):
        success, _ = self.register()
        stored = self.connection.execute("SELECT password_hash FROM users").fetchone()[0]
        self.assertTrue(success)
        self.assertNotEqual(stored, "correct horse battery")
        self.assertTrue(stored.startswith("$2"))

    def test_duplicate_username_is_rejected(self):
        self.assertTrue(self.register()[0])
        self.assertFalse(self.register()[0])

    def test_login_succeeds_with_correct_credentials(self):
        self.register()
        self.assertEqual(login_user(self.connection, "tester", "correct horse battery")["username"], "tester")

    def test_login_rejects_wrong_password_and_unknown_user(self):
        self.register()
        self.assertIsNone(login_user(self.connection, "tester", "incorrect password"))
        self.assertIsNone(login_user(self.connection, "missing", "incorrect password"))

    def test_create_and_read_record(self):
        self.register()
        user_id = login_user(self.connection, "tester", "correct horse battery")["id"]
        record_id = create_record(self.connection, user_id, "2026-01-01T12:00:00+00:00",
                                  "Test location", 4.2, 12.0, False, "Test note")
        records = get_records(self.connection, user_id)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], record_id)
        self.assertEqual(records[0]["place"], "Test location")

    def test_update_record_changes_values(self):
        self.register()
        user_id = 1
        record_id = create_record(self.connection, user_id, "2026-01-01", "Old place", 2.0, 5.0, False)
        changed = update_record(self.connection, record_id, user_id, "2026-01-02",
                                "New place", 5.0, 8.0, True, "Updated")
        self.assertTrue(changed)
        self.assertEqual(get_records(self.connection, user_id)[0]["place"], "New place")

    def test_delete_record_removes_it(self):
        self.register()
        user_id = 1
        record_id = create_record(self.connection, user_id, "2026-01-01", "Place", 2.0, 5.0, False)
        self.assertTrue(delete_record(self.connection, record_id, user_id))
        self.assertEqual(get_records(self.connection, user_id), [])

    def test_user_cannot_update_or_delete_another_users_record(self):
        self.register("first_user")
        self.register("second_user")
        record_id = create_record(self.connection, 1, "2026-01-01", "Private place", 2.0, 5.0, False)
        self.assertFalse(update_record(self.connection, record_id, 2, "2026-01-02",
                                       "Changed", 3.0, 5.0, False))
        self.assertFalse(delete_record(self.connection, record_id, 2))
        self.assertEqual(len(get_records(self.connection, 1)), 1)
        self.assertEqual(get_records(self.connection, 2), [])

    def test_legacy_user_database_keeps_existing_accounts_and_accepts_new_users(self):
        legacy_path = Path(self.temp_dir.name) / "legacy.db"
        legacy = sqlite3.connect(legacy_path)
        legacy.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE, password TEXT NOT NULL)")
        legacy.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                       ("legacy_user", hash_password("legacy password")))
        legacy.commit()
        legacy.close()

        upgraded = connect_db(legacy_path)
        initialise_db(upgraded)
        self.assertIsNotNone(login_user(upgraded, "legacy_user", "legacy password"))
        self.assertTrue(register_user(upgraded, "new_user", "new account password")[0])
        upgraded.close()


if __name__ == "__main__":
    unittest.main()
