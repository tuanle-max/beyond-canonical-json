# DISCREPANCY_REPORT_v2 — Gate G1 (J01–J04, executed)

Artifact column = `derived/results/j0*.json` from the harness at seed 42 (deterministic: re-running the three scripts reproduces the files byte for byte). Manuscript column = the hardcoded values in `tex/MANUSCRIPT_SSOT.tex` (line references in the metric cell).

| Metric | Manuscript Claim (Hypothesis) | Artifact Reality (Ground Truth) | Verdict |
|---|---|---|---|
| J01 Total cases (L232) | 330 | 330 | MATCH |
| J01 Equivalent pairs (L247) | 150 | 150 | MATCH |
| J01 Non-equivalent pairs (L247) | 150 | 150 | MATCH |
| J01 Ambiguous cases (L248) | 30 | 30 | MATCH |
| J01 Equivalence failures (L247) | 0/150 | 0/150 | MATCH |
| J01 Unsafe collapses (L247) | 0/150 | 0/150 | MATCH |
| J01 Ambiguous fail-closed (L229) | 30/30 | 30/30 | MATCH |
| J01 CP upper bound (0 failures) (L229) | 1.98% | 1.98% | MATCH |
| J02 A0 Equiv. Disagreement (L266) | 150/150 | 150/150 | MATCH |
| J02 A0 Unsafe Collapse (L267) | 12/150 | 0/150 | **MISMATCH - LEAD AUTHOR MUST UPDATE LATEX** |
| J02 A0 Ambiguous Accept. (L268) | 30/30 | 30/30 | MATCH |
| J02 A1 Equiv. Disagreement (L266) | 0/150 | 0/150 | MATCH |
| J02 A1 Unsafe Collapse (L267) | 0/150 | 0/150 | MATCH |
| J02 A1 Ambiguous Accept. (L268) | 0/30 | 0/30 | MATCH |
| J02 A1+pid Equiv. Disagreement (L266) | 0/150 | 0/150 | MATCH |
| J02 A1+pid Unsafe Collapse (L267) | 0/150 | 0/150 | MATCH |
| J02 A1+pid Ambiguous Accept. (L268) | 0/30 | 0/30 | MATCH |
| J02 A1+CI Equiv. Disagreement (L266) | 0/150 | 0/150 | MATCH |
| J02 A1+CI Unsafe Collapse (L267) | 0/150 | 0/150 | MATCH |
| J02 A1+CI Ambiguous Accept. (L268) | 0/30 | 0/30 | MATCH |
| J02 A2 Equiv. Disagreement (L266) | 0/150 | 0/150 | MATCH |
| J02 A2 Unsafe Collapse (L267) | 0/150 | 0/150 | MATCH |
| J02 A2 Ambiguous Accept. (L268) | 0/30 | 0/30 | MATCH |
| J02 A1+pid Mismatch Detect. (L271) | 20/20 | 20/20 | MATCH |
| J02 A1+pid Benign False Pos. (L272) | 0/20 | 0/20 | MATCH |
| J02 A1+CI Regression Detect. (L275) | 10/10 | 10/10 | MATCH |
| J02 A1+CI Benign False Pos. (L276) | 0/20 | 0/20 | MATCH |
| J03 Benign mutations -> false positives (task) | 0/20 | 0/20 | MATCH |
| J03 Profile mismatches detected (task) | 20/20 | 20/20 | MATCH |
| J04 Events replayed (task) | 100 | 100 | MATCH |
| J04 Root equality (Py vs JS) (task) | 100/100 | 100/100 | MATCH |
| J04 Inclusion proof validity (task) | 100/100 | 100/100 | MATCH |

## Summary

- Metrics compared: **32**
- MATCH: **31**
- MISMATCH: **1**

### Mismatches requiring the Lead Author to update MANUSCRIPT_SSOT.tex

- **J02 — A0 Unsafe Collapse** (L267): manuscript `12/150` vs artifact `0/150`

### Why the A0 unsafe-collapse differs (mechanism, not a bug)

A0 is implemented as the raw JCS of the full input document. JCS is canonical and injective over distinct JSON values, so two documents with different business meaning necessarily produce different A0 bytes: the collapse count is structurally 0. The manuscript's `12/150` therefore describes a *lossy* A0 (one that omits or merges fields, e.g. a legacy leaf without `currency`), not the `Raw JCS` that the J02 row names. Either the A0 definition or the number must be corrected by the Lead Author.

