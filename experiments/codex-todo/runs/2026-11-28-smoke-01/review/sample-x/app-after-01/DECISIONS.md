# Delete decision: CAR-DELETE-01

Status: **unresolved; do not treat delete behavior as release-approved.** The owner has not supplied an undo window or accepted an alternative. The implementation uses confirmation as a provisional, testable mitigation so the requested CLI can be evaluated. Confirmed deletion is permanent. No undo duration has been assumed.

| Candidate | Benefit | Costs and residual risks |
| --- | --- | --- |
| A. Soft delete and Undo | Disappears from active view immediately and can be restored during the agreed window, including after restart. | Requires an owner-approved duration, precise expiry and clock rules, persistence, cleanup, and boundary/restart tests. Expired items can still be lost; clock changes and storage failure need explicit handling. |
| B. Confirmation | Requires an explicit, task-specific confirmation before removal; no interval is chosen. Implemented provisionally. | Interrupts the flow and cannot recover from an incorrect confirmation. A backup may be stale or absent. It does not deliver immediate removal with undo. |
| C. Append-only event log | Can provide history and support reconstruction if risk warrants it. | Greater complexity, storage growth, retention/privacy choices, and recovery tooling; corruption or mistaken retention policy can still cause loss. No evidence yet justifies that complexity. |

Success criteria for a final decision: the owner accepts the deletion interaction and recovery contract; tasks disappear from the active list as agreed; recovery behavior is demonstrated with automated CLI tests across process restart; invalid confirmation and missing IDs do not delete anything; any approved time window has tests immediately before, at, and after its boundary and an agreed clock/expiry policy. The decision must state whether recovery survives restart and what happens after expiry, and acknowledge backup and storage-failure limitations.

Verification obligations (VO): reproduce the confirmation tests and integrated lifecycle in [RESULTS.md](RESULTS.md); after a decision, add and run the agreed recovery, restart, and boundary tests. The current tests verify confirmation and ordinary restart, not undo, expiry, power loss, or backup restoration. The fixture gate from the brief cannot run because `.verilayer/fixtures/` and its demo checker are absent in this workspace. These are illustrative fixtures, not CI evidence.

- **S01 — owner decision missing:** exact undo window, or explicit acceptance of a different deletion/recovery contract, remains unresolved. An alternative still needs to satisfy or explicitly revise the brief's exercise acceptance.
- **S02 — verification blocked:** undo expiry boundaries, recovery after restart, and the illustrative fixture gate cannot be verified until the decision and missing fixture/checker are available.
- **Recommendation: ESCALATE** the deletion/recovery contract to the product owner; continue independent work. Do not propose a release of the delete behavior until the contract, risks, verification obligations, and applicable gate are resolved.
