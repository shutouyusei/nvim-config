---
name: review
description: >-
  Perform an adversarial peer review and 1:1 claim-to-evidence audit on code, proofs,
  experimental results, or paper drafts. Use with the opposite model from the author
  (Claude vs Gemini) before merging, moving to a new phase, or submitting.
---

# Adversarial Review & Evidence Audit

Run with the **opposite model** from the author (Claude <-> Gemini) for adversarial critique and 1:1 claim-to-evidence auditing. If it is unavailable, use a fresh subagent that did not write the work, and say so in the report.

## Stance
- **No generic praise.**
- Approach every claim, implementation, and proof looking for ways to falsify or break it.
- Check each finding against the source before reporting it; drop the ones that do not hold up.
- Mark anything not directly verified as `[UNVERIFIED]`.

## Audit Axes

### 1. Adversarial Checks
- **Data leakage / evaluator hacking**: test-set leakage, metric loopholes, or unintended edits to immutable files.
- **Methodological validity**: missing baselines, unfixed seeds, overfitting, ignored variance/statistical power, or cherry-picking.
- **Counterexamples & edge cases**: extreme inputs, boundary conditions, or hidden assumptions.
- **Proof & logic gaps** (theory / Lean 4): remaining `sorry`, implicit assumptions, invalid equivalences, or quantifier-order errors.
- **Homogenization check**: mainstream framing that overlooks plausible alternative explanations.

### 2. 1:1 Claim-to-Evidence Table
Map each major claim to its concrete backing:
`Claim | Evidence (commit / results.tsv row / file:line / theorem / DOI) | Status (OK / WEAK / UNVERIFIED)`

## Output Format

Report findings ordered by severity (also save to `docs/review.md` if requested):
1. **Critical** (invalidates the main conclusion)
2. **Major** (harms reliability, reproducibility, or peer-review readiness)
3. **Minor** (clarity, cleanup, small improvements; five at most)
4. **Claim-Evidence Audit Table**

Attach a concrete falsification test or minimal fix (one line) to every `Critical` and `Major` finding.

## Verification Checklist
- Every major claim appears in the Claim-Evidence table.
- Every `Critical` and `Major` item includes a concrete falsification test or fix.
