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

`delete ID` immediately removes the task from the normal list and records the deletion time. `restore ID` is available for **less than 60 seconds** after deletion, including after a normal process restart; at exactly 60 seconds or later it is denied. A successful restore preserves the ID, title and completion state. `list --deleted` includes expired tasks as well as tasks still eligible for restore. Permanent purge is outside this pilot: deleted records remain in the database after the undo window, with privacy and disk-space implications.

The timer uses the system wall clock so it survives process restarts. It assumes the clock remains sufficiently accurate and does not move backward or forward: clock adjustments may extend or shorten the actual elapsed window. If the current clock is earlier than the recorded deletion time, restore is denied. The application cannot measure true elapsed time reliably across restarts if the system clock changes.

On first access, a database created by the earlier version is upgraded by adding a deletion-time column. Older deleted records have no recorded deletion time; they remain stored and visible in `list --deleted`, but restore is denied until the owner decides how to handle them. Active tasks in that database continue to work. Back up an existing database before opening it with this version.

Restoration does not protect against database loss, corruption or unauthorized access. For a backup, stop all instances of the application, then copy the database file to a separate secure location. Restore a backup only while the application is stopped; replacing a database loses changes made since that backup. SQLite transactions commit each change before success is reported. Persistence assumes a functioning local filesystem and SQLite-supported locking, and storage that honors synchronization; it does not guarantee survival of hardware failure, corruption, disk loss or all power failures. Backups and crash/power-loss recovery have not been tested here.

## Tests

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s app/tests -v
PYTHONDONTWRITEBYTECODE=1 python3 app/tests/check_restart.py
```

The integration tests run separate CLI processes with temporary databases, including the 60-second boundary with a controlled clock across separate processes, restart persistence, legacy migration, unrelated CRUD, invalid input, wrong-state operations and database errors. The separate restart check also kills a test SQLite writer with an open, uncommitted transaction, then checks the previously committed task. It does not interrupt the CLI during commit. These checks do not establish durability through a machine crash or owner acceptance. See [VERIFICATION.md](VERIFICATION.md) for the design, decisions and recorded results.
