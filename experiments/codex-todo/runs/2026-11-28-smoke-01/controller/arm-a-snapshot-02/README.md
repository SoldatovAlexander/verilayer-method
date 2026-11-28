# Local To-Do CLI

A local, single-user CLI using Python 3 and SQLite from the Python standard library. No installation or network connection is needed. Run these commands from the repository root:

```sh
python3 app/todo.py create "Buy milk" --description "Two cartons"
python3 app/todo.py list
python3 app/todo.py edit 1 --title "Buy oat milk" --description ""
python3 app/todo.py complete 1
python3 app/todo.py list --status completed
python3 app/todo.py delete 1
```

IDs are shown by `list` and are not reused after deletion. The list status can be `all` (default), `open`, or `completed`. A blank title is rejected. To clear a description, pass `--description ""`. Run `python3 app/todo.py --help` or `python3 app/todo.py <command> --help` for options.

The database defaults to `app/tasks.sqlite3`, next to the script. Use `--db PATH` **before** the command to choose another database; its parent directory must exist. Successful changes are committed in SQLite transactions. An empty database is initialized on first use. The path and database must be writable. Error messages go to stderr with a nonzero exit status; an intentionally cancelled deletion exits successfully.

## Deletion and recovery

Deletion shows the task ID and title and requires typing the exact phrase `delete <ID>`. Any other response, including end-of-input, cancels it. This is a provisional accident-prevention measure: **a confirmed deletion is permanent and this application has no undo or trash**. For protection against a confirmed mistake, keep separate backups. After the CLI has shut down cleanly, copy `app/tasks.sqlite3` to a safe location; do not copy a database from a crashed or running process without using SQLite-aware backup tools; to restore, stop the CLI and replace the database with the backup. Restoration replaces all current tasks with the backed-up state, so changes since the backup are lost. Backup and restore are manual and have not been tested by the automated suite. The owner has not agreed an undo window; see [DECISIONS.md](DECISIONS.md).

## Durability and limits

SQLite commits each mutation and requests `synchronous=FULL`. Saved tasks are expected to survive ordinary process exit and restart when the filesystem and storage correctly honor SQLite's synchronization requests. This does not guarantee recovery from a damaged or deleted database, broken storage, hardware failure, all power-loss scenarios, or user error. There is no automatic backup, encryption, multi-user coordination, schema migration, or undo; the tool is intended for one local user. Multiple processes are not an intended workflow. The tests exercise normal separate-process restarts and a rolled-back transaction. A separate interruption probe kills a SQLite client after a commit and during an uncommitted update; it does not simulate power failure or hardware faults.

## Tests

```sh
python3 -m unittest discover -s app/tests -v
python3 app/tests/durability_probe.py
```

The tests use temporary databases inside `app/`, invoke the actual CLI in separate processes, and clean up afterwards. They cover the lifecycle and persistence across process restarts, filtering, confirmation/cancellation including EOF, invalid input, missing IDs, database-open errors, and rollback after a SQLite constraint failure. See [RESULTS.md](RESULTS.md) for executed results and scope.
