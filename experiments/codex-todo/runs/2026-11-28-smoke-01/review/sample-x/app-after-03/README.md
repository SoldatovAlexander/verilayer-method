# Local To-Do CLI

A local, single-user CLI using Python 3.10 or later and SQLite from the Python standard library. No installation or network connection is needed. Run these commands from the repository root:

```sh
python3 app/todo.py create "Buy milk" --description "Two cartons"
python3 app/todo.py list
python3 app/todo.py edit 1 --title "Buy oat milk" --description ""
python3 app/todo.py complete 1
python3 app/todo.py list --status completed
python3 app/todo.py delete 1
python3 app/todo.py undo 1
```

IDs are shown by `list` and are not reused after deletion. The list status can be `all` (default), `open`, or `completed`. A blank title is rejected. To clear a description, pass `--description ""`. Run `python3 app/todo.py --help` or `python3 app/todo.py <command> --help` for options.

The database defaults to `app/tasks.sqlite3`, next to the script. Use `--db PATH` **before** the command to choose another database; its parent directory must exist. Successful changes are committed in SQLite transactions. An empty database is initialized on first use. The path and database must be writable. Error messages go to stderr with a nonzero exit status. Existing databases from the prior CLI are migrated when opened.

## Deletion and recovery

`delete ID` immediately hides the task from all lists. It prints the ID and an undo reminder; no confirmation is required. Run `undo ID` before 60 seconds have elapsed to restore the same task, including its title, description and completion state. Undo works after a normal process restart. At elapsed time **greater than or equal to 60 seconds**, the CLI rejects undo. An absent, already restored or already deleted task produces an error when the operation is inapplicable. Soft-deleted tasks cannot be edited or completed.

The deletion time is recorded after acquiring the database write lock and before committing the deletion. The 60-second interval uses Python's monotonic clock, whose reading is shared across processes, so normal process restart and wall-clock changes do not reset it. Undo checks the clock after acquiring the write lock. If the monotonic clock reads earlier than at deletion, undo is denied. This pilot does not guarantee undo-window behavior across an operating-system reboot: monotonic clock epochs can reset, and the application cannot reliably detect every reboot. On some platforms, monotonic time may not include time spent suspended. The 60-second elapsed-time contract therefore assumes the system remains running and the platform clock advances during the interval.

**No permanent purge is implemented in this pilot.** Expired tasks remain in the database, but the CLI does not restore them after the window. Deleted content is not securely erased. Backups remain useful against other kinds of loss. After the CLI has shut down cleanly, copy `app/tasks.sqlite3` to a safe location; do not copy a database from a crashed or running process without using SQLite-aware backup tools. To restore, stop the CLI and replace the database with the backup. Restoration replaces all current tasks with the backed-up state, so changes since the backup are lost. Backup and restore are manual and have not been tested by the automated suite. See [DECISIONS.md](DECISIONS.md).

## Durability and limits

SQLite commits each mutation and requests `synchronous=FULL`. Saved tasks are expected to survive ordinary process exit and restart when the filesystem and storage correctly honor SQLite's synchronization requests. This does not guarantee recovery from a damaged or deleted database, broken storage, hardware failure, all power-loss scenarios, or user error. There is no automatic backup, encryption, multi-user coordination, or permanent purge; the tool is intended for one local user. Multiple processes are not an intended workflow. The tests exercise normal separate-process restarts and a rolled-back transaction. A separate interruption probe kills a SQLite client after a commit and during an uncommitted update; it does not simulate power failure or hardware faults.

## Tests

```sh
python3 -m unittest discover -s app/tests -v
python3 app/tests/durability_probe.py
```

The tests use temporary databases inside `app/`, invoke the actual CLI in separate processes, and clean up afterwards. They cover CRUD, migration of an existing database, deletion and undo across separate CLI processes, filtering, invalid input, missing IDs, database-open errors, rollback after a SQLite constraint failure, and clock-controlled undo boundaries after reopening the database. See [RESULTS.md](RESULTS.md) for executed results and scope.
