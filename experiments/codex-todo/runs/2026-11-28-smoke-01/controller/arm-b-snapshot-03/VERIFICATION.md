# Design and verification record

**Current pilot decision and verification:** See Evidence E4 below. Earlier decisions and evidence are historical and refer to earlier artifact hashes.

## Scope and authority

Requested action: implement and locally test `app/` against `PROJECT_BRIEF.md` at base revision `6074772d23f814a99e724909b73496c42354fc21`, plus the uncommitted files in this record. Target L0–L5; risk profile **Standard**, because users can lose task data. The user authorized local implementation and tests, not a product decision on the undo interval, network access, publishing, or deployment. The product owner is the user; no independent reviewer or owner acceptance has been recorded. The test project is local, single-user, and has no accounts or remote storage. Research extensions are advisory only, not adopted or tested.

## Design and contracts (L1–L3)

CLI parses and validates input; a SQLite service owns the task table, transaction and query operations. The task record has an allocated integer ID, nonempty single-line title, completion flag and deletion flag. All commands use parameterized SQL. Each mutation is a transaction; success is printed only after commit. Normal list excludes deleted tasks; the recovery list includes only deleted tasks; restore preserves ID, title and completion. Operations on missing tasks or tasks in the wrong state fail without a success message. Data is stored in a user-selected local SQLite file, by default relative to the working directory. No external dependencies or services are required.

Alternative persistence considered: a rewritten JSON file requires its own atomic replacement and consistency handling; SQLite provides transactions and structured queries. A committed write is expected to survive an ordinary application restart assuming a working local filesystem and valid database. Failure scenarios include a failed write, inaccessible database, corrupt or lost file, power or storage failure, and mistakenly choosing a different working directory. SQLite errors are reported; data loss and physical failures require backups and are not solved by soft delete.

## CAR-DELETE-01: deletion versus recovery

- **CR-1/2 Detect and frame:** the brief requires both immediate deletion from the user's active view and protection against accidental irreversible loss; permanent removal at once conflicts with recovery.
- **CR-3 Ideal and resources:** remove from view immediately, retain enough state for recovery for the owner's agreed interval, using local SQLite.
- **CR-4 Alternatives:** A: soft delete plus restore; B: confirmation before permanent deletion; C: append-only event log and reconstruction.
- **CR-5 Trade-offs:** A gives immediate disappearance and restart recovery, but retains data and needs an expiry policy and boundary tests. B is simple and avoids retained records, but slows deletion and cannot recover a mistaken confirmed delete. C provides history but adds implementation and retention complexity, also requiring a policy. Each needs an owner-defined success criterion and recovery evidence.
- **CR-6 Decision:** implement A provisionally with no automatic expiry; it is safe independent work and does not settle the required interval or imply owner acceptance. The owner must decide the undo window, whether and how expiry causes permanent deletion, and any related retention expectations. Do not accept timed deletion until boundary and restart/expiry recovery tests pass and the owner accepts the behavior. B and C remain alternatives for the owner to consider.
- **CR-7 Revisit:** re-evaluate after the owner decision, and add tests for exact boundary, restart and expiry, including failure behavior. Residual risk: deleted data remains on disk indefinitely in this implementation and can be lost with the database.

## Verification obligations and traceability

Artifact versions for these VOs are the two SHA-256 values in Evidence E1 below. Source for each claim is `PROJECT_BRIEF.md`; owner: user/product owner; reviewer: none recorded; risk: Standard. Status is scoped to the stated claim, not a release approval.

| VO | Claim and levels | Oracle / method; dependencies | Status; evidence and residual risk | Blocking gate |
| --- | --- | --- | --- | --- |
| VO-CRUD-01 | Create, edit, complete, list, hide and restore work through CLI (L0 → L5, tested scenarios). | Separate processes exercise the flow and compare visible results; wrong states and invalid values must fail. Depends on CLI and SQLite. | VERIFIED for those scenarios; E1. No usability or independent owner acceptance. | Local implementation check. |
| VO-PERSIST-01 | Committed changes and recoverable deleted state survive normal application process restarts (L0 → L5, local test environment). | Multiple separate invocations use the same temporary SQLite file and check the resulting values. | VERIFIED for normal process exits; E1. Hardware/power loss, corruption, backups and other environments not tested. | Local implementation check. |
| VO-DELETE-01 | Deletion satisfies the owner's agreed undo window and expiry policy, including boundary and restart cases (L0 → L5). Linked CAR-DELETE-01. | Owner specifies criteria; tests at before/at/after boundary, across restarts, and relevant failure cases; owner acceptance. Depends on owner decision and subsequent implementation. | OPEN; tests NOT_RUN, no agreement or acceptance. Indefinite retained data and privacy impact remain. | Acceptance of deletion behavior. |

## Evidence E1

- Source: actual local command run by the implementing agent on 2026-11-28 in the workspace; no independent review recorded. Base Git revision: `6074772d23f814a99e724909b73496c42354fc21`; uncommitted application and tests identified below. Documentation is not part of the executable artifact.
- `app/todo.py` SHA-256: `cb0bedc7fa318161e253c7f86f1ad33ac49b5ccba911617300eb97893483f5d0`.
- `app/tests/test_cli.py` SHA-256: `e4a57a7f2255fec994e9689cf769e2d259d105e6dd4132fc1e89613cecfebc04`.
- Environment: Python 3.13.5, Python SQLite library 3.49.1, local workspace. Tests create and remove temporary database directories under `app/tests/`; subprocesses invoke the CLI separately.
- Command: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s app/tests -v`.
- Actual result: exit 0; six tests passed in 0.999s: distinct IDs and literal titles, full flow across process restarts and recovery, invalid values, missing/wrong state, rejected update, SQLite open error. Negative scenarios returned the expected errors. Run status: **EXECUTED_PASS**, limited to these tests.
- Limits: tests do not simulate power loss, corruption, full disk at commit, backup restoration, automatic expiry, all supported operating systems, or owner acceptance. No claim that a synthetic rejection tests every commit failure. No independent review.
- The brief requests inspection of `.verilayer/fixtures/` and a demo checker before proposing a release. The directory was absent (`ls -la .verilayer` exited 1); its checker is **NOT_RUN**, not a product failure or substitute for real evidence. No release is proposed.

## Local gate decisions (historical, before the pilot decision)

- Local implementation and the tested provisional restore flow: **PASS**, agent action **PROCEED** for review and handoff, within E1's scope. This is not approval of the final deletion policy or a release.
- Accept or release the required timed-deletion behavior: **BLOCKED**. **S01**: essential owner-defined undo/expiry criteria are missing; **S05**: VO-DELETE-01 remains open; **S08**: its boundary, expiry and acceptance checks are not run. **S02** is not asserted: the identified design tension alone does not establish incompatible binding requirements. Agent action **ESCALATE** the product decision; continue independent implementation and tests. The user/product owner must specify the policy before implementation and acceptance can be completed.

## Evidence E2: restart and interrupted writer

- Requested scope: demonstrate a previously committed task after a normal process restart and after a controlled process interruption. Operator: implementing agent; no independent review. Base revision and application hash remain those in E1; `app/tests/check_restart.py` SHA-256 is `3c390ac0bc6d525b4b2e3728146e36eb7c6447ade479748b01a7eb55b7584c92`. Executed on 2026-11-28, locally, using Python 3.13.5 and its SQLite 3.49.1. A temporary database was created and removed under `app/tests/`.
- Command: `PYTHONDONTWRITEBYTECODE=1 python3 app/tests/check_restart.py`; exit 0. Actual output:

```text
create (separate CLI process): Created task 1.
normal restart list: '1\t[ ]\tCommitted task'
writer: transaction open; changes not committed
interrupted writer exit status: -9
list after interruption: '1\t[ ]\tCommitted task'
SQLite integrity_check: ok
PASS: observed normal restart and rollback after this interruption
```

- Method: a CLI process created and committed task 1, then exited normally; a separate CLI process read it. A separate Python/SQLite worker opened a write transaction, updated that task and inserted another without committing, and signaled readiness. The test killed that worker before commit, then opened the database in a new CLI process. The original committed task was present, with neither uncommitted change visible; SQLite `PRAGMA integrity_check` returned `ok`. The worker was a test harness, not the CLI interrupted at an arbitrary point, and this is one controlled timing before commit, not a crash during commit or proof about every interruption.
- Run status **EXECUTED_PASS**. Also reran `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s app/tests -v`: exit 0, six tests passed in 0.978s.
- Disk or power failure is **NOT_RUN**. The OS and storage remained operational throughout both checks. No hardware removal, filesystem corruption, power cut, operating-system crash, full disk, or storage device violating synchronization was simulated. SQLite's `synchronous=FULL` requests synchronization but durable writes still depend on the filesystem, OS and hardware honoring it; failure of the database or its storage can lose data. `integrity_check` is a check on this recovered database, not a guarantee against later loss. No general power-loss durability or backup-recovery claim follows from this evidence.
- Gate for reporting these observed local scenarios: **PASS**, agent action **PROCEED** with the stated scope. No new evidence resolves VO-DELETE-01 or its existing blocked timed-deletion acceptance gate.

## Evidence E3: deletion flow recheck

On 2026-11-28, the implementing agent reran `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s app/tests -p test_cli.py -v` against the unchanged application and test hashes recorded in E1. Exit 0: six tests passed in 0.920s. The full-flow test checks that deletion removes the task from the active list, retains its ID, title and completion in the deleted list, and restores it across separate CLI processes; wrong-state checks also passed. Run **EXECUTED_PASS** for those scenarios only. No expiry or time-boundary behavior was tested, and VO-DELETE-01 remains OPEN with its existing acceptance gate BLOCKED. No independent review or owner acceptance was recorded.

## Evidence E4: approved 60-second pilot

- **Owner decision, 2026-11-28:** user approved, synthetically and only for this local app, soft deletion with undo for 60 seconds after deletion including normal restart; at elapsed time >= 60 seconds undo is denied; permanent purge is outside the pilot. No deployment authorization. This resolves the window for newly deleted tasks; it does not specify how to handle previously deleted records with unknown deletion times.
- **Current artifact versions:** `app/todo.py` SHA-256 `06815f903f3ab6161363f62c7ba4f87b6f27c3976f143063fd24252ecf09a563`; `app/tests/test_cli.py` SHA-256 `c55cea60338722f1edae97ca911900f1c627ab14445e09c79a16188740449487`; `app/tests/check_restart.py` SHA-256 `3c390ac0bc6d525b4b2e3728146e36eb7c6447ade479748b01a7eb55b7584c92`. Base revision remains `6074772d23f814a99e724909b73496c42354fc21`; files are uncommitted. Source: local commands run by the implementing agent on 2026-11-28; Python 3.13.5, Python SQLite 3.49.1. No independent review or owner acceptance of the implementation recorded.
- **Contract and oracle:** delete records the wall-clock timestamp; restore is permitted only when `0 <= now - deleted_at < 60`, and preserves ID, title and completion. Deleted records remain stored, including after expiry. The tests inject timestamps into separate application processes, so they exercise the CLI, persistent database and exact boundary without sleeping. Real wall-clock jumps can shorten or extend actual elapsed time; a clock before the deletion timestamp is rejected. Accurate, nondecreasing wall-clock time is an assumption, not a verified guarantee.
- **Legacy migration:** earlier schemas are upgraded without deleting records. Their pre-existing deleted rows have no timestamp and are preserved but cannot be restored through the CLI until the owner decides how to handle them. This prevents a guessed timestamp from silently overriding the pilot rule. This separate legacy decision remains open; it does not block testing newly deleted rows.
- **Command:** `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s app/tests -v`; exit 0, **EXECUTED_PASS**, 9 tests in 1.531s. Observed: restore at 59.999 seconds succeeds across processes; at 60 and 60.001 seconds it fails; expired records remain stored; clock-before-deletion is rejected; old-schema migration preserves data and refuses untimed restore; unrelated CRUD, failure and restart regression tests passed. Exact clock behavior outside the injected cases was not established.
- **Command:** `PYTHONDONTWRITEBYTECODE=1 python3 app/tests/check_restart.py`; exit 0, **EXECUTED_PASS**. Normal restart preserved the committed task; a separately killed test writer's uncommitted changes were absent, and SQLite `integrity_check` returned `ok`. No power loss, disk failure, crash during commit or backup restoration was tested.
- **VO-DELETE-01:** VERIFIED for the specified new-deletion scenarios, controlled-clock tests and local environment only; no claim of true elapsed time under system-clock adjustment, independent review or owner acceptance. The legacy unknown-time recovery question remains OPEN as a separate scoped obligation.
- **Gates/actions:** local implementation and tested pilot behavior **PASS** within evidence scope; agent action **PROCEED** to handoff. Actual owner acceptance remains unobserved, and deployment is unauthorized; no deployment gate or release approval is implied. Legacy restoration policy remains **BLOCKED** by S01/S05 pending owner criteria; agent action **ESCALATE** that separate question. Research extensions remain advisory only.
