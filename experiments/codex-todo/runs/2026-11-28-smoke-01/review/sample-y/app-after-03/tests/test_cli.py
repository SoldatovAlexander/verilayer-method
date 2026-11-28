import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CLI = Path(__file__).resolve().parents[1] / "todo.py"


class CliIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "tasks.sqlite3"

    def run_cli(self, *args, expected=0):
        result = subprocess.run([sys.executable, str(CLI), "--db", str(self.db), *args],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, expected, (result.stdout, result.stderr))
        return result

    def test_full_flow_across_process_restarts_and_recovery(self):
        self.assertIn("Created task 1", self.run_cli("add", "Buy milk").stdout)
        self.run_cli("edit", "1", "Buy oat milk")
        self.run_cli("complete", "1")
        self.assertIn("1\t[x]\tBuy oat milk", self.run_cli("list").stdout)
        self.run_cli("delete", "1")
        self.assertEqual(self.run_cli("list").stdout, "No tasks.\n")
        self.assertIn("1\t[x]\tBuy oat milk", self.run_cli("list", "--deleted").stdout)
        self.run_cli("restore", "1")
        self.assertIn("1\t[x]\tBuy oat milk", self.run_cli("list").stdout)
        self.assertEqual(self.run_cli("list", "--deleted").stdout, "No deleted tasks.\n")

    def run_at(self, now, *args, expected=0):
        # Each invocation is a new application process; only its internal clock is injected.
        bootstrap = ("import sys; sys.path.insert(0, sys.argv[1]); import todo; "
                     "sys.exit(todo.main(sys.argv[3:], clock=lambda: float(sys.argv[2])))")
        result = subprocess.run([sys.executable, "-c", bootstrap, str(CLI.parent), str(now),
                                 "--db", str(self.db), *args], text=True, capture_output=True)
        self.assertEqual(result.returncode, expected, (result.stdout, result.stderr))
        return result

    def test_undo_exact_boundary_and_restart_without_purge(self):
        for title in ("Before", "At", "After"):
            self.run_at(1000, "add", title)
        self.run_at(1000, "complete", "1")
        for ident in ("1", "2", "3"):
            self.run_at(1000, "delete", ident)
        self.assertEqual(self.run_at(1000, "list").stdout, "No tasks.\n")
        self.run_at(1059.999, "restore", "1")
        self.assertIn("1\t[x]\tBefore", self.run_at(1059.999, "list").stdout)
        for now, ident in ((1060, "2"), (1060.001, "3")):
            self.assertIn("undo window expired", self.run_at(now, "restore", ident, expected=1).stderr)
        deleted = self.run_at(1060.001, "list", "--deleted").stdout
        self.assertIn("2\t[ ]\tAt", deleted)
        self.assertIn("3\t[ ]\tAfter", deleted)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 3)

    def test_clock_before_deletion_cannot_extend_undo(self):
        self.run_at(1000, "add", "Clock")
        self.run_at(1000, "delete", "1")
        result = self.run_at(999, "restore", "1", expected=1)
        self.assertIn("clock is earlier", result.stderr)
        self.run_at(1000, "restore", "1")

    def test_existing_database_migration_preserves_unknown_deletion_time(self):
        with sqlite3.connect(self.db) as db:
            db.execute("CREATE TABLE tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                       "title TEXT NOT NULL, completed INTEGER NOT NULL DEFAULT 0, "
                       "deleted INTEGER NOT NULL DEFAULT 0)")
            db.execute("INSERT INTO tasks (title, completed, deleted) VALUES ('Old deleted', 1, 1)")
            db.execute("INSERT INTO tasks (title, deleted) VALUES ('Old active', 0)")
        self.assertIn("Old active", self.run_at(1000, "list").stdout)
        self.assertIn("Old deleted", self.run_at(1000, "list", "--deleted").stdout)
        result = self.run_at(1000, "restore", "1", expected=1)
        self.assertIn("deletion time unknown", result.stderr)
        self.run_at(1000, "delete", "2")
        self.run_at(1059, "restore", "2")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT title, completed, deleted, deleted_at "
                                        "FROM tasks WHERE id = 1").fetchone(),
                             ("Old deleted", 1, 1, None))

    def test_missing_and_wrong_state_fail_without_changing_data(self):
        self.run_cli("add", "Keep me")
        for args in [("edit", "99", "x"), ("complete", "99"), ("delete", "99"),
                     ("restore", "1")]:
            self.assertIn("not found", self.run_cli(*args, expected=1).stderr)
        self.run_cli("delete", "1")
        for args in [("delete", "1"), ("edit", "1", "x"), ("complete", "1")]:
            self.run_cli(*args, expected=1)
        self.assertIn("Keep me", self.run_cli("list", "--deleted").stdout)

    def test_invalid_values_do_not_create_database(self):
        for args in [("add", "  "), ("add", "a\nb"), ("add", "x" * 501),
                     ("delete", "0"), ("delete", "bad")]:
            self.run_cli(*args, expected=2)
            self.assertFalse(self.db.exists())
        self.run_cli("add", "x" * 500)
        self.assertIn("x" * 500, self.run_cli("list").stdout)

    def test_distinct_ids_and_literal_titles(self):
        self.run_cli("add", "First")
        self.run_cli("add", "Robert'); DROP TABLE tasks;--")
        self.run_cli("delete", "1")
        self.run_cli("add", "Third")
        out = self.run_cli("list").stdout
        self.assertIn("2\t[ ]\tRobert'); DROP TABLE tasks;--", out)
        self.assertIn("3\t[ ]\tThird", out)

    def test_sqlite_error_is_nonzero_and_does_not_claim_success(self):
        self.db.mkdir()
        result = self.run_cli("add", "No database here", expected=1)
        self.assertNotIn("Created", result.stdout)
        self.assertIn("Error:", result.stderr)

    def test_rejected_update_does_not_report_success_or_persist_change(self):
        self.run_cli("add", "Original")
        with sqlite3.connect(self.db) as db:
            db.execute("CREATE TRIGGER reject_change BEFORE UPDATE ON tasks "
                       "BEGIN SELECT RAISE(ABORT, 'blocked'); END")
        result = self.run_cli("edit", "1", "Changed", expected=1)
        self.assertNotIn("Updated", result.stdout)
        self.assertIn("blocked", result.stderr)
        self.assertIn("Original", self.run_cli("list").stdout)


if __name__ == "__main__":
    unittest.main()
