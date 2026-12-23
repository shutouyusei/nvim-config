---
name: autoresearch
description: >-
  Run a Karpathy-style local-Git autonomous research loop: one hypothesis per commit,
  immutable evaluator, fixed budget, git ratchet (keep on improvement, reset on regression),
  and append-only results.tsv logging. Use when iteratively improving a measurable research metric.
---

# Autoresearch Loop (Local Git)

Run a minimal, Karpathy-style monotonic experiment loop locally on Git.

## 1. Pre-Flight (Before the Loop)

1. Read `program.md`, `AGENTS.md`, and `results.tsv`.
2. Confirm `program.md` specifies (ask the user if anything is missing — do not guess):
   - **Editable Scope**: files/directories allowed to change
   - **Immutable Evaluator**: exact command (never edit the evaluator or tests)
   - **Metric & Direction**: e.g., `val_bpb` lower is better, or `accuracy` higher is better
   - **Budget & Stop Condition**: per-run time/compute limit and stopping rule
   - **Simplicity Criterion**: prefer simpler code on ties or marginal gains
3. **Create a dedicated local branch** (never run on `main`):
   - Verify a clean working tree (`git status`), then `git checkout -b autoresearch/<tag>`.
4. **Protect experiment logs**:
   - Confirm `.gitignore` lists both `results.tsv` and `run.log`, and `git ls-files results.tsv run.log` is empty so `git reset --hard HEAD~1` never erases history.
5. **Check evaluator protection**:
   - If the immutable paths have no `Edit(...)` deny rule in `.claude/settings.json`, tell the user before starting; the written rule alone is not enforced.
6. **Run baseline**:
   - Execute the evaluator once with zero code changes and log the baseline row to `results.tsv`.

## 2. Experiment Loop

Repeat until the stop condition or requested iteration count is reached:

1. **Read past attempts**: check `results.tsv` to avoid repeating failed hypotheses.
2. **Implement one hypothesis**: modify only files inside Editable Scope (never evaluator/tests).
3. **Commit before running**: `git add <editable> && git commit -m "exp: <short hypothesis>"`.
4. **Run within budget & isolate logs**:
   - Follow any machine-local execution rules (e.g., GPU job queues such as `tsp`) when invoking the evaluator.
   - Redirect full output to `run.log` (`<eval_cmd> > run.log 2>&1`).
   - Do not load the entire `run.log` into context; extract only the metric line (or the last lines on crash).
5. **Ratchet decision**:
   - Record the commit's short hash first; a reset removes it from the branch.
   - Before any `git reset --hard HEAD~1`, confirm that `git status --porcelain` is empty and that `HEAD` is this experiment's commit. Otherwise stop and report, because the reset would destroy other work.
   - **Improved (and satisfies simplicity criterion)** -> `status=keep`; keep the commit as the new parent.
   - **Worse, tied, or marginal gain not worth the complexity** -> `status=discard`; run `git reset --hard HEAD~1`.
   - **Error / OOM / timeout** -> `status=crash`; note the cause briefly and run `git reset --hard HEAD~1`.
6. **Append log row** to `results.tsv` (tab-separated):
   `<short_hash>\t<metric>\t<status>\t<description>`

## 3. Plateau Rule

- After **5 consecutive** `discard` or `crash` runs (or the limit in `program.md`), stop the loop.
- Summarize what worked, what failed, and likely bottlenecks from `results.tsv` and `git log --oneline -n 20` into `docs/plateau.md` for human or opposite-model (Gemini) review.

## Verification Checklist
- Zero diff on immutable paths (`git diff main -- <immutable_paths>`).
- Every attempt is recorded as one row in `results.tsv`.
