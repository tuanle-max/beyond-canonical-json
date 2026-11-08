# STATISTICAL_AUDIT — G2

Exact one-sided 95% Clopper–Pearson upper bound, alpha = 0.05. For k = 0 the bound is the closed form `1 - alpha^(1/n)` (equivalently `Beta.ppf(0.95; 1, n)`).

| block | metric | k/n | computed upper | claimed | verdict |
|---|---|---|---|---|---|
| J01 | equiv_failures | 0/150 | 0.019773 | 0.019773 | MATCH |
| J01 | unsafe_collapses | 0/150 | 0.019773 | — | n/a |
| J01 | ambiguous_accepted | 0/30 | 0.095034 | 0.094792 | **MISMATCH** |
| J02 A1 | equiv_disagreement | 0/150 | 0.019773 | — | n/a |
| J02 A1 | unsafe_collapse | 0/150 | 0.019773 | — | n/a |
| J02 A1 | ambiguous_accept | 0/30 | 0.095034 | — | n/a |
| J02 A1+pid | equiv_disagreement | 0/150 | 0.019773 | — | n/a |
| J02 A1+pid | unsafe_collapse | 0/150 | 0.019773 | — | n/a |
| J02 A1+pid | ambiguous_accept | 0/30 | 0.095034 | — | n/a |
| J02 A1+CI | equiv_disagreement | 0/150 | 0.019773 | — | n/a |
| J02 A1+CI | unsafe_collapse | 0/150 | 0.019773 | — | n/a |
| J02 A1+CI | ambiguous_accept | 0/30 | 0.095034 | — | n/a |
| J02 A2 | equiv_disagreement | 0/150 | 0.019773 | — | n/a |
| J02 A2 | unsafe_collapse | 0/150 | 0.019773 | — | n/a |
| J02 A2 | ambiguous_accept | 0/30 | 0.095034 | — | n/a |
| J02 | profile benign FP | 0/20 | 0.139108 | — | n/a |
| J02 | regression benign FP | 0/20 | 0.139108 | — | n/a |
| J03 | benign false positive | 0/20 | 0.139108 | — | n/a |

## Key confirmations

- **0/150 → 0.019773 (1.98%)**: matches the manuscript RQ2 statement `≤ 1.98%`.
- **0/30 → 0.095034 (9.50%)**. The task quotes `0.094792`; the exact bound is 0.095034, a difference of 0.000242. `0.094792` would require n ≈ 30.08, which is not a denominator used anywhere in the J-blocks — it is a derivation slip in the task text, not a property of the artifacts.
- 0/20 → 0.139108 (13.91%); 0/10 → 0.258866 (25.89%).

## Clustered-dependency check

The unit of observation is a **pair** (one Bernoulli trial per pair). The generator gives every pair a distinct `event_id` and a distinct instant, so no pair enters a metric's denominator twice and the binomial model is appropriate:

- equivalent ids `EQ-<family>-<i>` (i unique), instants `BASE_MS + i*60s`;
- non-equivalent ids `NEQ-<family>-<i>`, disjoint from the equivalent ids;
- ambiguous ids `AMB-000..029` = 15 missing `currency` + 15 missing `scale`, all distinct.

Two caveats the paper must not overstate:

1. The same 150 pairs underlie every A-configuration, so the per-config intervals are **correlated across configs**; each bound is individually valid, but the configs cannot be treated as independent samples.
2. No multiplicity adjustment: the bounds are marginal, not simultaneous.

## Mismatches

- **J01 ambiguous_accepted** (0/30): claimed `0.094792` vs computed `0.095034`

