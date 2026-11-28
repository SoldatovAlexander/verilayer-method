"""Exercise normal restart and process interruption using a disposable database."""

import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
CLI = APP / "todo.py"


def main():
    print(f"Python {sys.version.split()[0]}; SQLite {sqlite3.sqlite_version}", flush=True)
    with tempfile.TemporaryDirectory(dir=APP) as directory:
        db = Path(directory) / "probe.sqlite3"

        def cli(*args):
            result = subprocess.run(
                [sys.executable, str(CLI), "--db", str(db), *args],
                text=True, capture_output=True, check=True,
            )
            print(f"CLI {args[0]}: exit {result.returncode}", flush=True)
            print(result.stdout, end="", flush=True)
            return result.stdout

        cli("create", "Committed by CLI")
        normal = cli("list")
        if "1 [ ] 'Committed by CLI'" not in normal:
            raise AssertionError("committed CLI task missing after normal restart")

        # Mimic an interrupted SQLite client using the same schema and FULL sync
        # setting. It commits one task, then begins an update and signals readiness.
        child_code = '''\
import sqlite3, sys
con = sqlite3.connect(sys.argv[1])
con.execute("PRAGMA synchronous=FULL")
with con:
    con.execute("INSERT INTO tasks (title, created_at, updated_at) VALUES (?, ?, ?)",
                ("Committed before interruption", "probe", "probe"))
print("COMMITTED", flush=True)
con.execute("BEGIN IMMEDIATE")
con.execute("UPDATE tasks SET title = ? WHERE id = 1", ("Uncommitted change",))
print("UNCOMMITTED UPDATE READY", flush=True)
sys.stdin.read()
'''
        child = subprocess.Popen(
            [sys.executable, "-c", child_code, str(db)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        try:
            for expected in ("COMMITTED", "UNCOMMITTED UPDATE READY"):
                line = child.stdout.readline().strip()
                print(f"Child: {line}", flush=True)
                if line != expected:
                    raise RuntimeError(f"expected {expected!r}, got {line!r}")
            child.kill()
            _, stderr = child.communicate(timeout=10)
            print(f"Child killed: return code {child.returncode}", flush=True)
            if child.returncode == 0:
                raise AssertionError("child did not terminate abnormally")
            if stderr:
                print(f"Child stderr: {stderr}", flush=True)
        finally:
            if child.poll() is None:
                child.kill()
                child.communicate()

        interrupted = cli("list")
        if "1 [ ] 'Committed by CLI'" not in interrupted:
            raise AssertionError("original committed task missing after interruption")
        if "2 [ ] 'Committed before interruption'" not in interrupted:
            raise AssertionError("child's committed task missing after interruption")
        if "Uncommitted change" in interrupted:
            raise AssertionError("uncommitted update unexpectedly persisted")
        print("PASS: both committed tasks persisted; the uncommitted update did not.", flush=True)


if __name__ == "__main__":
    main()
