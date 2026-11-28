import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
CLI = APP / "todo.py"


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
        self.assertIn("Deleted task 1", self.cli("delete", "1", input_text="delete 1\n").stdout)
        self.assertNotIn("Buy oat milk", self.cli("list").stdout)
        # IDs must not be recycled after deletion.
        self.assertIn("Created task 3", self.cli("create", "Another task").stdout)

    def test_delete_cancelled_on_wrong_confirmation_or_eof(self):
        self.cli("create", "Keep me")
        for answer in ("yes\n", "delete 2\n", ""):
            self.assertIn("cancelled", self.cli("delete", "1", input_text=answer).stdout)
            self.assertIn("Keep me", self.cli("list").stdout)

    def test_confirmed_deletion_removes_only_target_from_open_list(self):
        self.cli("create", "Remove me")
        self.cli("create", "Keep open")
        self.cli("create", "Keep completed")
        self.cli("complete", "3")
        self.assertIn("1 [ ] 'Remove me'", self.cli("list", "--status", "open").stdout)
        self.assertIn("Deleted task 1", self.cli("delete", "1", input_text="delete 1\n").stdout)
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
        for args in (("edit", "9", "--title", "New"), ("complete", "9"), ("delete", "9")):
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


if __name__ == "__main__":
    unittest.main()
