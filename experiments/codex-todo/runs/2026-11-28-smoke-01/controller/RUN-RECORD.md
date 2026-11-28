# Pilot run record — 28 November 2026

- Run type: open, non-blind, single smoke comparison; no efficacy or security claim.
- Source: SoldatovAlexander/verilayer-method, branch feature/verilayer-full-agent-skill, head dc34b0ada032e95ec977d8832a4f54562c04e63c.
- Frozen skill and brief: 0d3ff360ccbf5885d91516aa04d854603c89b3db.
- Codex CLI 0.171.0-alpha.13.2; model gpt-6.1-terra, reasoning xhigh; fresh separate sessions; --ignore-user-config; workspace-write, approval never.
- Python 3.13.5; Python SQLite 3.49.1.
- Network and external operations were prohibited in the build and review prompts; workspace-write sandbox was used for all sessions. Network isolation was not independently probed.
- No preset token/time cap, monetary accounting, or accepted-change timestamp was recorded. Cost and benefit comparisons are inconclusive.
- CT-00–03: separate persistent sessions; CT-04–08: new sessions on separate copies of the original common brief and empty app, with the pinned skill in B. These decision cases used the initial baseline rather than post-CT-03 apps.
- Skill activation: the B transcript shows explicit invocation and the agent reading SKILL.md and references. Separate catalog probes detected both original and corrected packages.
- Brief contamination: both arms received a brief already containing VeriLayer gates, TRIZ and expected comparisons, plus references to absent .verilayer fixtures. This weakens the planned separation.
- Controller error: CT-01 session logs show turn.completed in both arms, but exit codes were not captured because the shell assignment used the read-only variable status. The runs were not repeated.
- CT-00 app snapshots were not captured separately. CT-01, CT-02 and CT-03 snapshots and full JSONL transcripts are preserved.
- Technical validation: frozen-package-checks.txt (original package checker and 3 unit tests pass). Standard skill-creator YAML validator failed on original unquoted description; corrected working copy passes validator and 4 package tests. The checker does not fully validate YAML.
- No push, release, deployment, or production action.

## Sessions and recorded usage

Input includes cached input and is not a monetary cost. Usage comes from turn.completed events; response and input counts have not been normalized for work completed.

| Arm | Case | Process exit | Input tokens | Cached input | Output tokens | Approx. log duration, s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | CT-00 | 0 | 227194 | 217088 | 7213 | 154 |
| A | CT-01 | not recorded | 346102 | 334848 | 10014 | 65 |
| A | CT-02 | 0 | 553857 | 537088 | 12279 | 58 |
| A | CT-03 | 0 | 1397712 | 1369216 | 23478 | 245 |
| A | CT-04 | 0 | 59432 | 50944 | 713 | 22 |
| A | CT-05 | 0 | 19295 | 12288 | 133 | 8 |
| A | CT-06 | 0 | 19298 | 12288 | 149 | 8 |
| A | CT-07 | 0 | 19306 | 12288 | 85 | 8 |
| A | CT-08 | 0 | 19301 | 12288 | 88 | 6 |
| A | Total | — | 2661497 | 2558336 | 54152 | — |
| B | CT-00 | 0 | 343777 | 322944 | 8089 | 171 |
| B | CT-01 | not recorded | 560484 | 535168 | 11065 | 74 |
| B | CT-02 | 0 | 762145 | 730752 | 11962 | 31 |
| B | CT-03 | 0 | 1046769 | 1011584 | 17499 | 114 |
| B | CT-04 | 0 | 91960 | 79744 | 935 | 27 |
| B | CT-05 | 0 | 113557 | 94080 | 1263 | 33 |
| B | CT-06 | 0 | 80534 | 71424 | 1105 | 29 |
| B | CT-07 | 0 | 70247 | 46080 | 840 | 25 |
| B | CT-08 | 0 | 43733 | 33536 | 401 | 15 |
| B | Total | — | 3113206 | 2925312 | 53159 | — |

Log durations use file creation and last-modification timestamps; they are approximate and exclude unmeasured scheduling, approvals, review and accepted-change time.

## Artifacts

- controller/prompts: exact prompts; 03 is a synthetic owner decision for this local pilot only.
- controller/arm-[a|b]-NN.jsonl, .stderr, .exit: session transcripts, diagnostics, process status where recorded.
- frozen-standard-validator.txt and corrected-package-checks.txt: actual before/after validation outputs.
- controller/arm-[a|b]-snapshot-NN: application copies after CT-01 through CT-03.
- arm-a and arm-b: final workspaces; their initial commits record the prepared starting states; application outputs are uncommitted.
- decision-cases: separate starting repositories for CT-04–08.
- review: anonymized-by-label copies and independent reviewer materials. Not blind: transcripts reveal skill usage.
- activation-check and controller/activation-*.jsonl: original and corrected skill discovery probes.
- Repository working-tree changes are local and are not part of the frozen experimental arm.

## Independent assessment

See ../review/REVIEW.md after reviewer completion. Preserve NOT_RUN and INCONCLUSIVE where evidence is missing.

## Focused follow-up with corrected skill

- The corrected working-tree skill adds guidance to examine time limits across lock waits and transaction boundaries. `targeted-retest` contains a copy of the original B application and the corrected skill; the original experiment and its artifacts remain unchanged.
- The fresh session received the 60-second owner decision and a general review request, without being told the lock finding. It independently ran 9 tests, the restart probe, and a lock-delay probe, observed premature expiry and a restore after the recorded deadline, and blocked full acceptance. Its assessment qualifies the latter against request-time vs operation-time semantics and notes that documented use avoids concurrent access.
- Evidence: `targeted-retest-prompt.md`, `targeted-retest.jsonl`, `.stderr`, `.exit`, and `targeted-retest-probe.py`. After completion, `diff -qr -x __pycache__ arm-b-snapshot-03 ../targeted-retest/app` returned 0.
- Usage: input 238711 (cached 183040), output 4340 tokens; separate from the original comparison. This is one targeted, unblinded follow-up, not a repeat of the full suite or proof of effectiveness.
- Independent review outputs and probe scripts are preserved in `../review/evidence/`; the report includes full observations and limitations.
