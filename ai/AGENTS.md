# AI Research Operating Rules

Minimal shared rules for all research projects and machines (Claude Code / Antigravity / Gemini).

1. **Evidence First**
   - Tie every number, citation, theorem, and experimental result to a file path, command output, or verified DOI/arXiv ID.
   - Mark anything unverified as `[UNVERIFIED]`. Never fabricate citations or results.

2. **Immutable Evaluator**
   - Never modify evaluation scripts, tests, benchmark harnesses, or theorem statements without explicit human approval.

3. **One Hypothesis, Fixed Budget, Git Ratchet**
   - Run experiments on a dedicated local branch (`autoresearch/<tag>`), never directly on `main`.
   - One commit per hypothesis; run within a fixed budget; `keep` on verified improvement (without undue complexity), otherwise `git reset --hard HEAD~1`.
   - Append every attempt (`keep`, `discard`, or `crash`) to `results.tsv` (keep `results.tsv` and `run.log` untracked in `.gitignore`).

4. **Cross-Model Review**
   - Do not self-approve critical code, proofs, or paper drafts.
   - Use the opposite model (Claude <-> Gemini) or deterministic verifiers (tests, linters, compilers, Lean) to hunt for counterexamples, flaws, and unsupported claims.

5. **File Handoff & Context Reset**
   - At phase boundaries (survey -> experiment -> review/writing), write conclusions to Markdown under `docs/` and start a fresh session for the next phase.

## Rule & Skill Pruning
- Prefer simpler solutions at equal metrics.
- Periodically prune unused rules and skills to keep this file concise (~30 lines).
