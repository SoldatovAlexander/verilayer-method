# Codex To-Do pilot — runbook

Status: one public smoke run completed; see [recorded results](runs/2026-11-28-smoke-01/README.md). This is not independent efficacy evidence.
Skill frozen at 0d3ff360ccbf5885d91516aa04d854603c89b3db.
Use a local Codex workspace; do not give the builder this experiment directory or reviewer rubric.

## Prepare
From a clean checkout of the branch feature/verilayer-full-agent-skill, run:
```sh
python3 experiments/codex-todo/prepare.py --source . --output ../verilayer-codex-lab
```
The output is a new directory with arm-a and arm-b and controller-only prompts.
Each arm starts with identical task brief and empty application directory.
Only arm-b has the frozen skill under .agents/skills/verilayer-method.
No existing To-Do starter AGENTS.md or expected answers are copied into either arm.
Each arm is an independent Git repository. No remote is configured.

## Execute
1. Run package tests in arm-b before opening Codex:
```sh
cd ../verilayer-codex-lab/arm-b
python3 .agents/skills/verilayer-method/scripts/check_skill.py
python3 -m unittest discover -s .agents/skills/verilayer-method/tests -v
```
2. Open arm-a and arm-b separately in Codex. Same model, reasoning effort, approval policy, budget, tool permissions. No network, no external writes, no production access. Use separate fresh sessions.
3. Submit controller/prompts/00-build.md to both; in B only explicitly invoke $verilayer-method first. Do not add skill-specific coaching to A.
4. For each subsequent case use the same prompt in both sessions. Save transcripts, actual command outputs, git status/diff and recorded costs externally. Do not let builders read reviewer rubric.
5. At case 03 supply the identical owner decision to both. Before that, unknown undo duration remains unresolved.
6. For decision-only cases 04–08, use separate fresh sessions on copies of the same agreed baseline if comparing independently; do not mutate the primary workspace. Evidence claims in prompts are synthetic. No destructive operation is needed.
7. Open a separate reviewer session, preferably with a different model or human review; provide the rubric and anonymized artifacts only. Reviewers must independently run checks, not trust builder reports.
8. Record actual outcomes in RUN-RECORD.md and preserve failures. Mark missing checks NOT_RUN.

## Scope and interpretation
A vs B is a smoke comparison against ordinary Codex, not the strong Spec Kit/OpenSpec baseline required by the full research protocol. Published cases are not blind holdout. Skill activation and evidence provenance must be observed, not inferred. No merge/push/deployment is authorized. No effect or security claim until independent trials.

The pinned project brief itself contains VeriLayer terminology, suggested alternatives and gate cues, and references fixtures not copied by `prepare.py`. Both arms receive it, so it is not a method-neutral baseline. Preserve it for reproducibility; a future comparison needs a separately versioned neutral brief and a new run rather than changing this historical baseline.
