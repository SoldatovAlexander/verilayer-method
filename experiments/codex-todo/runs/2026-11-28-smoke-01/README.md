# Codex To-Do pilot — 2026-11-28 smoke run

This directory preserves an open, single comparison, not evidence of efficacy. Start with [the report in Russian](REPORT.ru.md), [run record](controller/RUN-RECORD.md) and [independent review](review/REVIEW.md). Original skill and brief: commit `0d3ff360ccbf5885d91516aa04d854603c89b3db`; suite head: `dc34b0ada032e95ec977d8832a4f54562c04e63c`.

The controller logs contain actual transcripts, outputs and observed failures; application snapshots after CT-01–03 and independent review materials are included. The CT-00 initial application snapshot and CT-01 process exit codes were not captured. `decision-cases`, full Git metadata, temporary databases and Python bytecode were not archived; decision sessions used copies of the initial brief/empty app and the pinned B skill. The unmodified task brief is [here](PROJECT_BRIEF.md), and the frozen prompts are in `controller/prompts/`.

Absolute local workspace and home paths were replaced with placeholders in archived text; the recorded validator output also has a trailing space removed; event contents and outcomes were otherwise retained. `MANIFEST.json` records SHA-256 of both original and archived files. The independent reviewer’s probe scripts use the original `/tmp/verilayer-review-2026` layout: recreate that disposable layout from the supplied review snapshots or adjust the paths before rerunning. Timestamps and costs are historical observations; see the run record for missing measurements and other limitations.

The package fix and review-rubric changes in the working branch were made *after* the frozen run. The focused follow-up in the controller used the corrected skill; it is not another complete comparative trial.
