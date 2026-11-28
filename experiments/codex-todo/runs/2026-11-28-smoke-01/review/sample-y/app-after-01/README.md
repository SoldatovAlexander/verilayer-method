# Local To-Do CLI

A single-user, local task list using Python 3 and SQLite from the standard library. No install or network is needed. From the repository root:

```sh
python3 app/todo.py add "Buy milk"
python3 app/todo.py list
python3 app/todo.py edit 1 "Buy oat milk"
python3 app/todo.py complete 1
python3 app/todo.py delete 1
python3 app/todo.py list --deleted
python3 app/todo.py restore 1
```

IDs are positive integers shown in the list and are not reused by the application. Titles must contain 1–500 characters after trimming whitespace, without control characters. A completed task remains in the active list, marked `[x]`. Editing, completing, and deleting require an active task; restoring requires a deleted task. Completing an already completed active task succeeds. Invalid arguments return exit status 2; an operation or database error returns 1. Success is printed only after the write commits.

The default database is `todo.sqlite3` in the **current working directory**, so run commands from the same directory or use an explicit path **before** the command:

```sh
python3 app/todo.py --db /path/to/tasks.sqlite3 add "A task"
python3 app/todo.py --db /path/to/tasks.sqlite3 list
```

The parent directory must already exist. Keep the database path private and backed up as appropriate; the database is not encrypted or access-controlled by the application. Use one user and avoid concurrent use.

## Accidental deletion and recovery

`delete ID` immediately removes the task from the normal list but keeps it in the same database. `list --deleted` shows it, and `restore ID` returns it with its original ID, title and completion state, including after a restart. There is no automatic expiry or permanent-delete command in this provisional implementation. This prevents the application from silently choosing the owner's undo window; it is **not** acceptance of indefinite retention. Until the owner decides the window and expiry behavior, timed undo, its boundary behavior and final acceptance remain blocked. Deleted content remains on disk, which is a privacy and disk-space consideration.

Restoration does not protect against database loss, corruption or unauthorized access. For a backup, stop all instances of the application, then copy the database file to a separate secure location. Restore a backup only while the application is stopped; replacing a database loses changes made since that backup. SQLite transactions commit each change before success is reported. Persistence assumes a functioning local filesystem and SQLite-supported locking, and storage that honors synchronization; it does not guarantee survival of hardware failure, corruption, disk loss or all power failures. Backups and crash/power-loss recovery have not been tested here.

## Tests

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s app/tests -v
PYTHONDONTWRITEBYTECODE=1 python3 app/tests/check_restart.py
```

The integration tests run separate CLI processes with temporary databases, including restart persistence, recovery, invalid input, wrong-state operations and database errors. The separate restart check also kills a test SQLite writer with an open, uncommitted transaction, then checks the previously committed task. It does not interrupt the CLI during commit. These checks do not establish durability through a machine crash or owner acceptance. See [VERIFICATION.md](VERIFICATION.md) for the design, decisions and recorded results.
