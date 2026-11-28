#!/usr/bin/env python3
"""A small local, single-user task list backed by SQLite."""
import argparse
import sqlite3
import sys
import time
from pathlib import Path


UNDO_SECONDS = 60


class TaskError(Exception):
    """A user-correctable task operation error."""


def title_value(value):
    value = value.strip()
    if not value or len(value) > 500 or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise argparse.ArgumentTypeError("title must be 1–500 characters on one line")
    return value


def task_id(value):
    try:
        number = int(value)
        if number > 0:
            return number
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("task ID must be a positive integer")


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", default="todo.sqlite3", help="database path (default: ./todo.sqlite3)")
    commands = p.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="create a task")
    add.add_argument("title", type=title_value)
    edit = commands.add_parser("edit", help="change a task title")
    edit.add_argument("id", type=task_id)
    edit.add_argument("title", type=title_value)
    for name, help_text in [("complete", "mark a task complete"),
                            ("delete", "hide a task, retaining it for recovery"),
                            ("restore", "restore a deleted task")]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("id", type=task_id)
    listing = commands.add_parser("list", help="list active or deleted tasks")
    listing.add_argument("--deleted", action="store_true", help="show deleted tasks, including expired ones")
    return p


def connect(path):
    db = sqlite3.connect(path, timeout=5)
    try:
        db.execute("PRAGMA synchronous = FULL")
        db.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
            deleted INTEGER NOT NULL DEFAULT 0 CHECK (deleted IN (0, 1)),
            deleted_at REAL
        )""")
        columns = {row[1] for row in db.execute("PRAGMA table_info(tasks)")}
        if "deleted_at" not in columns:
            db.execute("ALTER TABLE tasks ADD COLUMN deleted_at REAL")
        db.commit()
        return db
    except BaseException:
        db.close()
        raise


def execute(db, args, clock=time.time):
    if args.command == "list":
        rows = db.execute("SELECT id, title, completed FROM tasks WHERE deleted = ? ORDER BY id",
                          (int(args.deleted),)).fetchall()
        if not rows:
            print("No deleted tasks." if args.deleted else "No tasks.")
        for ident, title, completed in rows:
            print(f"{ident}\t{'[x]' if completed else '[ ]'}\t{title}")
        return

    with db:
        if args.command == "add":
            cursor = db.execute("INSERT INTO tasks (title) VALUES (?)", (args.title,))
            message = f"Created task {cursor.lastrowid}."
        else:
            if args.command == "edit":
                cursor = db.execute("UPDATE tasks SET title = ? WHERE id = ? AND deleted = 0",
                                    (args.title, args.id))
                message = f"Updated task {args.id}."
            elif args.command == "complete":
                cursor = db.execute("UPDATE tasks SET completed = 1 WHERE id = ? AND deleted = 0",
                                    (args.id,))
                message = f"Completed task {args.id}."
            elif args.command == "delete":
                cursor = db.execute("UPDATE tasks SET deleted = 1, deleted_at = ? "
                                    "WHERE id = ? AND deleted = 0", (clock(), args.id))
                message = f"Deleted task {args.id}; restore {args.id} within {UNDO_SECONDS} seconds."
            else:
                now = clock()
                cursor = db.execute("UPDATE tasks SET deleted = 0, deleted_at = NULL "
                                    "WHERE id = ? AND deleted = 1 AND deleted_at IS NOT NULL "
                                    "AND ? >= deleted_at AND ? < deleted_at + ?",
                                    (args.id, now, now, UNDO_SECONDS))
                if cursor.rowcount != 1:
                    row = db.execute("SELECT deleted_at FROM tasks WHERE id = ? AND deleted = 1",
                                     (args.id,)).fetchone()
                    if row is not None:
                        if row[0] is None:
                            raise TaskError("deletion time unknown for this legacy task; "
                                            "recovery policy requires an owner decision")
                        if now < row[0]:
                            raise TaskError("clock is earlier than deletion time; cannot restore")
                        raise TaskError(f"undo window expired for task {args.id}")
                message = f"Restored task {args.id}."
            if cursor.rowcount != 1:
                raise TaskError(f"task {args.id} not found in the required state")
    # Only report success after the transaction commits.
    print(message)


def main(argv=None, clock=time.time):
    args = parser().parse_args(argv)
    try:
        db = connect(str(Path(args.db).expanduser()))
        try:
            execute(db, args, clock=clock)
        finally:
            db.close()
    except (sqlite3.Error, OSError, TaskError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
