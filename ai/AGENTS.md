# AI Research Operating Rules

Minimal shared rules for all projects and machines (Claude Code / Antigravity / Gemini).
Rules 2 and 4 apply to research work only; ordinary software or config work can skip them.

1. **Evidence First**
   - Tie every number, citation, theorem, and experimental result to a file path, command output, or verified DOI/arXiv ID.
   - Mark anything unverified as `[UNVERIFIED]`. Never fabricate citations or results.

2. **Settings Before Scripts**
   - Write down and agree the theory and the settings (what is measured, how, and the expected outcome) before writing or running an analysis / experiment script, so results cannot reshape the question. Scripts may come earlier in an explicitly exploratory phase.

3. **Immutable Evaluator**
   - Never modify evaluation scripts, tests, benchmark harnesses, or theorem statements without explicit human approval.

4. **One Hypothesis, Fixed Budget, Git Ratchet (`autoresearch` mode)**
   - When running an `autoresearch` optimization loop (`program.md`), work on a dedicated local branch (`autoresearch/<tag>`), never directly on `main`.
   - One commit per hypothesis; run within a fixed budget; `keep` on verified improvement (without undue complexity), otherwise `git reset --hard HEAD~1`.
   - Append every attempt (`keep`, `discard`, or `crash`) to `results.tsv` (keep `results.tsv` and `run.log` untracked in `.gitignore`).

5. **Cross-Model Review**
   - Do not self-approve critical code, proofs, or paper drafts.
   - Use the opposite model (Claude <-> Gemini) or deterministic verifiers (tests, linters, compilers, Lean) to hunt for counterexamples, flaws, and unsupported claims. If neither is available, use a fresh subagent that did not write the work, and say so.
   - Check another agent's objection against the evidence before acting on it; it can be wrong.

6. **Shared Memory & File Handoff**
   - Keep concise shared project memory (current state, key decisions, pitfalls) in `docs/memory.md` so Claude and Gemini/Antigravity stay aligned: read it when present at session start and update it on major decisions or phase boundaries.
   - At phase boundaries (survey -> experiment -> review/writing), write conclusions to Markdown under `docs/` and start a fresh session for the next phase.

## Scope & Checking
- Do what was asked. List other work worth doing at the end and leave it alone.
- Run the tests for what changed once, and the full suite once at the end. Check further for risky changes, hard-to-reproduce bugs, and research results.

## Git & Pruning Hygiene
- **No AI attribution**: Never add `Co-Authored-By:` or AI attribution footers/trailers to commit messages or pull requests.
- Prefer simpler solutions at equal metrics, and periodically prune unused rules and skills to keep this file concise (~30 lines).
