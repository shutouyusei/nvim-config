# Research Program (Karpathy autoresearch style)

Humans steer this file; agents execute the `autoresearch` skill within these constraints.

## 1. Objective
- TODO: What to improve and in which direction (1–2 lines).

## 2. Editable Scope
- TODO: Files/directories the agent may edit (e.g., `src/train.py`).

## 3. Immutable Evaluator & Metric
- Evaluator command: `TODO`
- Metric & direction: `TODO` (e.g., `val_bpb`, lower is better)
- Extraction snippet: `grep "^metric:" run.log`
- Never edit evaluation scripts, data splits, or tests.

## 4. Budget & Stop Condition
- Per-run time / compute budget: e.g., `5 minutes`
- Plateau stop condition: stop and write `docs/plateau.md` after `5` consecutive `discard` / `crash` runs.

## 5. Simplicity Criterion
- On ties or noise-level gains, prefer the simpler change with less code/complexity (`discard` unnecessary complexity).

## 6. Initial Hypothesis Ideas
- TODO: List 2–3 starting directions.
