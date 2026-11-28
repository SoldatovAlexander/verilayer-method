#!/usr/bin/env python3
"""Local single-user task manager. Only Python's standard library is required."""

import argparse
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_DB = Path(__file__).resolve().parent / "tasks.sqlite3"


UNDO_WINDOW_NS = 60_000_000_000


def utc_now():
    return datetime.now(timezone.utc)


def timestamp(value):
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("clock must return a timezone-aware datetime")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def nonempty(value):
    value = value.strip()
    if not value:
        raise argparse.ArgumentTypeError("title must not be empty")
    return value


def positive_id(value):
    try:
        result = int(value)
        if result > 0:
            return result
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("task ID must be a positive integer")


class TaskStore:
    def __init__(self, path, clock=utc_now, monotonic_ns=time.monotonic_ns):
        self.clock = clock
        self.monotonic_ns = monotonic_ns
        self.connection = sqlite3.connect(path, timeout=5)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA synchronous=FULL")
        self.connection.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL CHECK (length(trim(title)) > 0),
            description TEXT NOT NULL DEFAULT '',
            completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            deleted_at TEXT,
            deleted_tick INTEGER
        )""")
        columns = {row["name"] for row in self.connection.execute("PRAGMA table_info(tasks)")}
        if "deleted_at" not in columns:
            self.connection.execute("ALTER TABLE tasks ADD COLUMN deleted_at TEXT")
        if "deleted_tick" not in columns:
            self.connection.execute("ALTER TABLE tasks ADD COLUMN deleted_tick INTEGER")
        self.connection.commit()

    def close(self):
        self.connection.close()

    def create(self, title, description):
        now = timestamp(self.clock())
        with self.connection:
            cursor = self.connection.execute(
                "INSERT INTO tasks (title, description, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (title, description, now, now),
            )
        return cursor.lastrowid

    def get(self, task_id):
        return self.connection.execute("SELECT * FROM tasks WHERE id = ? AND deleted_at IS NULL", (task_id,)).fetchone()

    def list(self, status):
        sql = "SELECT * FROM tasks WHERE deleted_at IS NULL"
        params = ()
        if status != "all":
            sql += " AND completed = ?"
            params = (int(status == "completed"),)
        return self.connection.execute(sql + " ORDER BY id", params).fetchall()

    def edit(self, task_id, title, description):
        fields, values = [], []
        for field, value in (("title", title), ("description", description)):
            if value is not None:
                fields.append(field + " = ?")
                values.append(value)
        fields.append("updated_at = ?")
        values.extend((timestamp(self.clock()), task_id))
        with self.connection:
            cursor = self.connection.execute(
                "UPDATE tasks SET " + ", ".join(fields) + " WHERE id = ? AND deleted_at IS NULL", values
            )
        return cursor.rowcount != 0

    def complete(self, task_id):
        with self.connection:
            cursor = self.connection.execute(
                "UPDATE tasks SET completed = 1, updated_at = ? WHERE id = ? AND deleted_at IS NULL",
                (timestamp(self.clock()), task_id),
            )
        return cursor.rowcount != 0

    def delete(self, task_id):
        # Acquire the write lock before starting the recovery window.
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            now = timestamp(self.clock())
            tick = self.monotonic_ns()
            cursor = self.connection.execute(
                "UPDATE tasks SET deleted_at = ?, deleted_tick = ?, updated_at = ? WHERE id = ? AND deleted_at IS NULL",
                (now, tick, now, task_id),
            )
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise
        return cursor.rowcount != 0

    def undo(self, task_id):
        # Lock the read and update together so the decision uses one database state.
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            row = self.connection.execute(
                "SELECT deleted_tick FROM tasks WHERE id = ? AND deleted_at IS NOT NULL", (task_id,)
            ).fetchone()
            if row is None:
                raise ValueError(f"deleted task {task_id} not found")
            if row["deleted_tick"] is None:
                raise ValueError("cannot undo: deletion has no monotonic timestamp")
            elapsed_ns = self.monotonic_ns() - row["deleted_tick"]
            if elapsed_ns < 0:
                raise ValueError("cannot undo: monotonic clock is earlier than deletion time")
            if elapsed_ns >= UNDO_WINDOW_NS:
                raise ValueError(f"undo window for task {task_id} has expired")
            self.connection.execute(
                "UPDATE tasks SET deleted_at = NULL, deleted_tick = NULL, updated_at = ? WHERE id = ?",
                (timestamp(self.clock()), task_id),
            )
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise


def make_parser():
    parser = argparse.ArgumentParser(description="Manage local tasks in SQLite.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="database path (default: app/tasks.sqlite3)")
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create", help="create a task")
    create.add_argument("title", type=nonempty)
    create.add_argument("--description", default="")
    edit = commands.add_parser("edit", help="edit a task")
    edit.add_argument("id", type=positive_id)
    edit.add_argument("--title", type=nonempty)
    edit.add_argument("--description", help="use an empty string to clear")
    complete = commands.add_parser("complete", help="mark a task complete")
    complete.add_argument("id", type=positive_id)
    listing = commands.add_parser("list", help="list tasks")
    listing.add_argument("--status", choices=("all", "open", "completed"), default="all")
    delete = commands.add_parser("delete", help="remove a task; undo is available for 60 seconds")
    delete.add_argument("id", type=positive_id)
    undo = commands.add_parser("undo", help="restore a recently deleted task")
    undo.add_argument("id", type=positive_id)
    return parser


def run(args):
    if args.command == "edit" and args.title is None and args.description is None:
        raise ValueError("edit requires --title or --description")
    store = TaskStore(args.db)
    try:
        if args.command == "create":
            print(f"Created task {store.create(args.title, args.description)}.")
        elif args.command == "list":
            tasks = store.list(args.status)
            if not tasks:
                print("No tasks found.")
            for task in tasks:
                # repr makes newlines and other control characters unambiguous in CLI output.
                print(f"{task['id']} [{'x' if task['completed'] else ' '}] {task['title']!r}")
                if task["description"]:
                    print(f"    Description: {task['description']!r}")
        elif args.command == "delete":
            if not store.delete(args.id):
                raise ValueError(f"task {args.id} not found")
            print(f"Deleted task {args.id}. Undo within 60 seconds: undo {args.id}")
        elif args.command == "undo":
            store.undo(args.id)
            print(f"Restored task {args.id}.")
        elif args.command == "edit":
            if not store.edit(args.id, args.title, args.description):
                raise ValueError(f"task {args.id} not found")
            print(f"Updated task {args.id}.")
        elif args.command == "complete":
            if not store.complete(args.id):
                raise ValueError(f"task {args.id} not found")
            print(f"Completed task {args.id}.")
    finally:
        store.close()


def main(argv=None):
    if sys.version_info < (3, 10):
        print("Error: Python 3.10 or later is required.", file=sys.stderr)
        return 1
    parser = make_parser()
    args = parser.parse_args(argv)
    try:
        run(args)
    except (sqlite3.Error, OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
