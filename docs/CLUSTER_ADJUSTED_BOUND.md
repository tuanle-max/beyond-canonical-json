# Cluster-adjusted (conservative) bound for equivalent-pair failure rate

**Status: CONSERVATIVE ESTIMATE - the actual intra-cluster correlation (ICC) is UNKNOWN and assumed here at 0.1 purely for illustration. This is not a measured quantity.**

## Design parameters

| symbol | value | source |
|---|---|---|
| n_total (equivalent pairs) | 150 | `derived/results/j01_summary.json` (`equivalent`) |
| k_families | 5 | five fault families |
| m (pairs per family) | 30 | 150 / 5 |
| ICC (assumed) | 0.1 | **assumed, not measured** |

## Calculation

1. Design effect: `DEFF = 1 + (m - 1) * ICC = 1 + (30 - 1) * 0.1 = 3.9`
2. Effective sample size: `n_eff = n_total / DEFF = 150 / 3.9 = 38.4615`
3. One-sided Clopper-Pearson upper bound for **0 failures** at 95%:
   `bound = 1 - 0.05^(1 / n_eff) = 1 - 0.05^(1 / 38.4615) = 0.074933 = 7.49%`

## Result

- DEFF = **3.9**
- n_eff = **38.4615** (nominally ~38.5)
- Conservative upper bound on the equivalent-pair failure rate = **7.49%** (one-sided 95%, exact).

## Caveats

- **The actual ICC is unknown.** 0.1 is an illustrative conservative assumption, not an estimate from data; a larger ICC would shrink `n_eff` and widen the bound further.
- The bound assumes no failures (k = 0), which matches the observed `equiv_failures = 0` in `j01_summary.json`.
- This is a *sensitivity* calculation to communicate how family clustering could inflate the uncertainty; it must not be read as a measured confidence interval.
- **Arithmetic note:** computing the formula exactly with `n_eff = 150 / 3.9 = 38.4615` gives **0.0749 (7.49%)**; using rounded `n_eff = 38.5` gives 0.0749 (7.49%). The value stated in the task prompt (~7.56%) is **not reproducible** from its own inputs and is superseded by the exact computation above.
