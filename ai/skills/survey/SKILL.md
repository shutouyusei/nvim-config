---
name: survey
description: >-
  Conduct a primary-source literature and prior-work survey with verified DOI/arXiv IDs,
  structured comparison tables, limitations, and contrarian viewpoints. Use when asked to
  survey papers, compare related work, or ground a research hypothesis in literature.
---

# Primary-Source Survey

Ground literature surveys in primary sources only (local PDFs, Zotero/arXiv MCP, or web search pointing to original papers) to prevent hallucinations and homogenization. Best suited for Gemini (long context).

## Steps

1. **Confirm Scope**
   - Clarify the research topic, comparison axes (e.g., assumptions, complexity, datasets, metrics), and output path (default: `docs/survey.md`).

2. **Collect Primary Sources**
   - Retrieve original papers via local PDFs, Zotero/arXiv MCP, or web search.
   - Never fill bibliographic details or numbers from memory. Tag any unverified citation, claim, or metric as `[UNVERIFIED]`.

3. **Build Comparison Table**
   - Use the following columns (add domain-specific columns if needed):
     `Paper (Year) | DOI / arXiv ID | Core Claim | Method | Limitation | Delta vs Our Work`

4. **Anti-Homogenization Check**
   - Do not report only mainstream consensus. Include at least 1–2 contrarian viewpoints, negative results, or alternative approaches.

5. **Save & Hand Off**
   - Write the survey to `docs/survey.md` (or the requested path).
   - End with 2–3 testable hypothesis candidates for the next phase so a fresh session can pick them up directly.

## Verification Checklist
- Every row has a verified DOI/arXiv ID or `[UNVERIFIED]`.
- `Delta vs Our Work` is concrete for each paper.
- At least 1–2 limitations or contrarian viewpoints are included.
