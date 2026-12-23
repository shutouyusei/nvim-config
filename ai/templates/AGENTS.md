# Project AGENTS.md

Project-specific rules (see global `AGENTS.md` for shared research rules).

## Objective
- TODO: State the research question or target goal in 1–2 lines.

## Key Commands
- Run: TODO
- Test: TODO
- Immutable Evaluator: TODO

## Immutable Paths
- `tests/` (list evaluation scripts, data splits, or theorem files here)
- Enforce each path with a deny rule in `.claude/settings.json`, e.g. `Edit(/tests/**)`. A script can still write there, so also check `git diff` on these paths.

## Notes & Logs
- Shared memory (read at session start, update on key decisions/handoffs): `docs/memory.md`
- Survey, review, and plateau summaries: `docs/`
- Experiment ledger (untracked): `results.tsv` / latest output: `run.log`
