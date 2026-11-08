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
| J02 A0 Unsafe Collapse (L267) | 0/150 | 0/150 | MATCH |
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

> **History:** at Gate G1 this comparison flagged `J02 A0 Unsafe Collapse 12/150 vs 0/150`. The Lead Author then corrected the manuscript: `tab:j02` now reads `0/150` and the new `rem:a0-injective` remark explains why (raw JCS is injective). With the current SSOT every row below is a MATCH.

- Metrics compared: **32**
- MATCH: **32**
- MISMATCH: **0**

