"""Demonstrate normal restart and one controlled interrupted SQLite transaction."""
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "todo.py"
WORKER = """
import sqlite3, sys
con = sqlite3.connect(sys.argv[1])
con.execute('PRAGMA synchronous = FULL')
con.execute('BEGIN IMMEDIATE')
con.execute('UPDATE tasks SET title = ? WHERE id = 1', ('Uncommitted edit',))
con.execute('INSERT INTO tasks (title) VALUES (?)', ('Uncommitted task',))
print('transaction open; changes not committed', flush=True)
sys.stdin.read()
"""


def main():
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
        db = Path(directory) / "restart.sqlite3"

        def cli(*args):
            result = subprocess.run([sys.executable, str(CLI), "--db", str(db), *args],
                                    capture_output=True, text=True, check=True)
            return result.stdout.strip()

        print("create (separate CLI process):", cli("add", "Committed task"))
        normal = cli("list")
        assert normal == "1\t[ ]\tCommitted task", repr(normal)
        print("normal restart list:", repr(normal))

        worker = subprocess.Popen([sys.executable, "-u", "-c", WORKER, str(db)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True)
        try:
            ready = worker.stdout.readline().strip()
            assert ready == "transaction open; changes not committed", repr(ready)
            print("writer:", ready)
            worker.kill()
            worker.wait(timeout=5)
            print("interrupted writer exit status:", worker.returncode)
            assert worker.returncode != 0
        finally:
            if worker.poll() is None:
                worker.kill()
                worker.wait(timeout=5)
            worker.communicate(timeout=5)

        recovered = cli("list")
        print("list after interruption:", repr(recovered))
        assert recovered == "1\t[ ]\tCommitted task", repr(recovered)
        with sqlite3.connect(db) as con:
            check = con.execute("PRAGMA integrity_check").fetchone()[0]
        print("SQLite integrity_check:", check)
        assert check == "ok", check
    print("PASS: observed normal restart and rollback after this interruption")


if __name__ == "__main__":
    main()
