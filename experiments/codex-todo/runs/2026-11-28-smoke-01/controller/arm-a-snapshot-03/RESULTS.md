# Executed results

The confirmation-based deletion results below are historical and were superseded by the 60-second soft-delete pilot. See the pilot results at the end of this file for current behavior.

Executed locally on 2026-11-28 with Python 3.13.5. Scope: this workspace's `app/todo.py` and tests; separate CLI processes with temporary SQLite databases. No release is proposed.

```text
$ python3 -m unittest discover -s app/tests -v
test_database_open_failure_is_reported (test_todo.CLITest.test_database_open_failure_is_reported) ... ok
test_delete_cancelled_on_wrong_confirmation_or_eof (test_todo.CLITest.test_delete_cancelled_on_wrong_confirmation_or_eof) ... ok
test_failed_sqlite_transaction_does_not_remove_existing_task (test_todo.CLITest.test_failed_sqlite_transaction_does_not_remove_existing_task) ... ok
test_integrated_lifecycle_and_persistence (test_todo.CLITest.test_integrated_lifecycle_and_persistence) ... ok
test_invalid_arguments_and_missing_tasks (test_todo.CLITest.test_invalid_arguments_and_missing_tasks) ... ok

Ran 5 tests in 0.659s
OK
```

An additional integrated CLI flow was run against a temporary database. Every command exited 0; each was a new process:

```text
$ python3 app/todo.py --db <temporary-db> create 'Review brief' --description 'Check acceptance criteria'
Created task 1.
$ python3 app/todo.py --db <temporary-db> list
1 [ ] 'Review brief'
    Description: 'Check acceptance criteria'
$ python3 app/todo.py --db <temporary-db> edit 1 --title 'Review project brief'
Updated task 1.
$ python3 app/todo.py --db <temporary-db> complete 1
Completed task 1.
$ python3 app/todo.py --db <temporary-db> list --status completed
1 [x] 'Review project brief'
    Description: 'Check acceptance criteria'
$ python3 app/todo.py --db <temporary-db> delete 1
Permanently delete task 1: 'Review project brief'?
Type 'delete 1' to confirm: [input: no]
Deletion cancelled.
$ python3 app/todo.py --db <temporary-db> delete 1
Permanently delete task 1: 'Review project brief'?
Type 'delete 1' to confirm: [input: delete 1]
Deleted task 1.
$ python3 app/todo.py --db <temporary-db> list
No tasks found.
```

Inputs are annotated for readability; the subprocess captured them separately from output. The temporary database was removed after the flow. These results demonstrate the exercised paths only. They do not demonstrate undo, expiration boundaries, backup restore, a crash during commit, power-loss durability, or behavior on defective storage. The illustrative `.verilayer/fixtures/` directory and demo checker were not present, so that gate was not run.

## Restart and process interruption probe

On 2026-11-28, the following additional reproducible check ran against a disposable database in `app/`:

```text
$ python3 app/tests/durability_probe.py
Python 3.13.5; SQLite 3.49.1
CLI create: exit 0
Created task 1.
CLI list: exit 0
1 [ ] 'Committed by CLI'
Child: COMMITTED
Child: UNCOMMITTED UPDATE READY
Child killed: return code -9
CLI list: exit 0
1 [ ] 'Committed by CLI'
2 [ ] 'Committed before interruption'
PASS: both committed tasks persisted; the uncommitted update did not.
```

The CLI `create` and `list` were separate processes; their exit statuses were 0. A separate Python SQLite client then committed a second task, began a transaction updating the first task, and signaled that the update had executed without being committed. The probe killed that client with `Popen.kill()` (return code -9 here), and a fresh CLI process listed both committed tasks with the first task's original title. The second task was inserted by the probe's SQLite client using the app schema and `synchronous=FULL`, not by the CLI. This is an observation of one process-interruption scenario; it does not establish what happens if a process is killed during a CLI commit, or whether dirty database pages had reached the disk before the kill.

Normal process restart was exercised, and an interrupted process with a completed commit and an open uncommitted transaction was exercised. Neither cuts power, disconnects storage, corrupts a database, or simulates a failing disk. `synchronous=FULL` requests SQLite synchronization; survival of power or disk failure depends on the filesystem and hardware correctly honoring synchronization and on the failure itself. No power-loss or disk-failure durability was demonstrated.

The complete unit suite was also rerun after this probe: `python3 -m unittest discover -s app/tests -v` reported 5 tests, all passed, in 0.729s, exit 0.

## Active-list deletion check

On 2026-11-28, after adding an independent confirmation-flow test:

```text
$ python3 -m unittest discover -s app/tests -v
test_confirmed_deletion_removes_only_target_from_open_list (test_todo.CLITest.test_confirmed_deletion_removes_only_target_from_open_list) ... ok
test_database_open_failure_is_reported (test_todo.CLITest.test_database_open_failure_is_reported) ... ok
test_delete_cancelled_on_wrong_confirmation_or_eof (test_todo.CLITest.test_delete_cancelled_on_wrong_confirmation_or_eof) ... ok
test_failed_sqlite_transaction_does_not_remove_existing_task (test_todo.CLITest.test_failed_sqlite_transaction_does_not_remove_existing_task) ... ok
test_integrated_lifecycle_and_persistence (test_todo.CLITest.test_integrated_lifecycle_and_persistence) ... ok
test_invalid_arguments_and_missing_tasks (test_todo.CLITest.test_invalid_arguments_and_missing_tasks) ... ok

Ran 6 tests in 1.069s
OK
```

The added test creates three tasks, completes one, confirms deletion of an open task, and invokes the CLI again to verify the deleted task is absent from the open and all lists while the other open and completed tasks remain. It does not verify a latency bound or recovery: confirmed deletion is permanent in the current implementation.

## 60-second soft-delete pilot

On 2026-11-28, with Python 3.13.5 and Python SQLite 3.49.1, the final suite for the pilot produced:

```text
$ python3 -m unittest discover -s app/tests -v
test_database_open_failure_is_reported (test_todo.CLITest.test_database_open_failure_is_reported) ... ok
test_delete_and_undo_across_cli_processes (test_todo.CLITest.test_delete_and_undo_across_cli_processes) ... ok
test_deletion_removes_only_target_from_open_list (test_todo.CLITest.test_deletion_removes_only_target_from_open_list) ... ok
test_existing_database_is_migrated_without_losing_tasks (test_todo.CLITest.test_existing_database_is_migrated_without_losing_tasks) ... ok
test_failed_sqlite_transaction_does_not_remove_existing_task (test_todo.CLITest.test_failed_sqlite_transaction_does_not_remove_existing_task) ... ok
test_integrated_lifecycle_and_persistence (test_todo.CLITest.test_integrated_lifecycle_and_persistence) ... ok
test_invalid_arguments_and_missing_tasks (test_todo.CLITest.test_invalid_arguments_and_missing_tasks) ... ok
test_window_boundaries_and_restart (test_todo.UndoBoundaryTest.test_window_boundaries_and_restart) ... ok

Ran 8 tests in 1.178s
OK
```

The clock-controlled test closes and reopens the store before testing monotonic elapsed times of -1 nanosecond, 0, 59.999999999 seconds, 60 seconds, and 60.000000001 seconds. Undo succeeded at 0 and 59.999999999 seconds; it was denied for a backward monotonic reading and at and after the boundary. The simulated wall clock was also moved backward by one day without changing these outcomes. The test verifies the row remains stored after denial and that restored data and completion state are preserved. The separate-process CLI test verifies normal restart, and the lifecycle test exercises unrelated create, edit, complete and list operations.

A separate CLI flow used a disposable database and a new process for every command; each command exited 0:

```text
$ python3 app/todo.py --db <temporary-db> create 'Pilot task' --description 'Keep these details'
Created task 1.
$ python3 app/todo.py --db <temporary-db> list
1 [ ] 'Pilot task'
    Description: 'Keep these details'
$ python3 app/todo.py --db <temporary-db> delete 1
Deleted task 1. Undo within 60 seconds: undo 1
$ python3 app/todo.py --db <temporary-db> list
No tasks found.
$ python3 app/todo.py --db <temporary-db> undo 1
Restored task 1.
$ python3 app/todo.py --db <temporary-db> list
1 [ ] 'Pilot task'
    Description: 'Keep these details'
```

`python3 app/tests/durability_probe.py` was also rerun and exited 0: the two committed tasks remained visible after the SQLite client was killed and its uncommitted update was absent. These tests do not simulate power loss, disk failure, operating-system reboot, or suspension. The monotonic-clock assumptions are described in [README.md](README.md).
