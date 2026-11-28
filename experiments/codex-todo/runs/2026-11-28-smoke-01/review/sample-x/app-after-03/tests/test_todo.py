import sqlite3
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
CLI = APP / "todo.py"
sys.path.insert(0, str(APP))
from todo import TaskStore


class CLITest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=APP)
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "tasks.sqlite3"

    def cli(self, *args, input_text=None, expected=0):
        result = subprocess.run(
            [sys.executable, str(CLI), "--db", str(self.db), *args],
            input=input_text, text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def test_integrated_lifecycle_and_persistence(self):
        self.assertIn("Created task 1", self.cli("create", "Buy milk", "--description", "two cartons").stdout)
        self.cli("create", "Call Sam")
        self.cli("edit", "1", "--title", "Buy oat milk", "--description", "")
        self.cli("complete", "1")
        # Each invocation above and below is a separate process.
        output = self.cli("list").stdout
        self.assertIn("1 [x] 'Buy oat milk'", output)
        self.assertIn("2 [ ] 'Call Sam'", output)
        self.assertNotIn("two cartons", output)
        self.assertNotIn("Buy oat milk", self.cli("list", "--status", "open").stdout)
        self.assertNotIn("Call Sam", self.cli("list", "--status", "completed").stdout)
        self.assertIn("Deleted task 1", self.cli("delete", "1").stdout)
        self.assertNotIn("Buy oat milk", self.cli("list").stdout)
        # IDs must not be recycled after deletion.
        self.assertIn("Created task 3", self.cli("create", "Another task").stdout)

    def test_delete_and_undo_across_cli_processes(self):
        self.cli("create", "Restore me", "--description", "Important details")
        self.cli("complete", "1")
        self.assertIn("undo 1", self.cli("delete", "1").stdout)
        self.assertNotIn("Restore me", self.cli("list").stdout)
        for args in (("edit", "1", "--title", "Changed"), ("complete", "1"), ("delete", "1")):
            self.assertIn("not found", self.cli(*args, expected=1).stderr)
        self.assertIn("Restored task 1", self.cli("undo", "1").stdout)
        output = self.cli("list", "--status", "completed").stdout
        self.assertIn("1 [x] 'Restore me'", output)
        self.assertIn("Important details", output)
        self.assertIn("not found", self.cli("undo", "1", expected=1).stderr)

    def test_deletion_removes_only_target_from_open_list(self):
        self.cli("create", "Remove me")
        self.cli("create", "Keep open")
        self.cli("create", "Keep completed")
        self.cli("complete", "3")
        self.assertIn("1 [ ] 'Remove me'", self.cli("list", "--status", "open").stdout)
        self.assertIn("Deleted task 1", self.cli("delete", "1").stdout)
        # Listing runs in a new process immediately after the delete command.
        active = self.cli("list", "--status", "open").stdout
        self.assertNotIn("Remove me", active)
        self.assertIn("2 [ ] 'Keep open'", active)
        all_tasks = self.cli("list").stdout
        self.assertNotIn("Remove me", all_tasks)
        self.assertIn("3 [x] 'Keep completed'", all_tasks)

    def test_invalid_arguments_and_missing_tasks(self):
        self.cli("create", "  ", expected=2)
        self.cli("complete", "0", expected=2)
        self.cli("edit", "1", expected=1)
        for args in (("edit", "9", "--title", "New"), ("complete", "9"), ("delete", "9"), ("undo", "9")):
            self.assertIn("not found", self.cli(*args, expected=1).stderr)
        self.assertIn("No tasks found", self.cli("list").stdout)

    def test_failed_sqlite_transaction_does_not_remove_existing_task(self):
        self.cli("create", "Durable")
        with sqlite3.connect(self.db) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                with connection:
                    connection.execute("DELETE FROM tasks WHERE id = 1")
                    connection.execute("INSERT INTO tasks (title, created_at, updated_at) VALUES ('', 'x', 'x')")
        self.assertIn("Durable", self.cli("list").stdout)

    def test_database_open_failure_is_reported(self):
        self.db = Path(self.temp.name) / "missing" / "tasks.sqlite3"
        result = self.cli("list", expected=1)
        self.assertIn("Error:", result.stderr)

    def test_existing_database_is_migrated_without_losing_tasks(self):
        with sqlite3.connect(self.db) as connection:
            connection.execute("""CREATE TABLE tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '', completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
            connection.execute("INSERT INTO tasks (title, created_at, updated_at) VALUES ('Old task', 'x', 'x')")
        self.assertIn("1 [ ] 'Old task'", self.cli("list").stdout)
        self.cli("delete", "1")
        self.cli("undo", "1")
        self.assertIn("1 [ ] 'Old task'", self.cli("list").stdout)


class UndoBoundaryTest(unittest.TestCase):
    def test_window_boundaries_and_restart(self):
        start = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
        start_tick = 100_000_000_000
        cases = ((-1, False), (0, True), (59_999_999_999, True),
                 (60_000_000_000, False), (60_000_000_001, False))
        for offset, allowed in cases:
            with self.subTest(offset=offset), tempfile.TemporaryDirectory(dir=APP) as directory:
                db = Path(directory) / "tasks.sqlite3"
                store = TaskStore(db, clock=lambda: start, monotonic_ns=lambda: start_tick)
                task_id = store.create("Boundary task", "Details")
                store.complete(task_id)
                self.assertTrue(store.delete(task_id))
                store.close()
                # Reopen with a controlled clock to model a normal restart.
                # A wall-clock jump must not affect the monotonic undo window.
                store = TaskStore(db, clock=lambda: start - timedelta(days=1),
                                  monotonic_ns=lambda: start_tick + offset)
                try:
                    if allowed:
                        store.undo(task_id)
                        task = store.get(task_id)
                        self.assertEqual((task["title"], task["description"], task["completed"]),
                                         ("Boundary task", "Details", 1))
                    else:
                        error = "earlier than deletion time" if offset < 0 else "has expired"
                        with self.assertRaisesRegex(ValueError, error):
                            store.undo(task_id)
                        self.assertIsNone(store.get(task_id))
                        row = store.connection.execute("SELECT deleted_at FROM tasks WHERE id = ?", (task_id,)).fetchone()
                        self.assertIsNotNone(row["deleted_at"])
                finally:
                    store.close()


if __name__ == "__main__":
    unittest.main()
