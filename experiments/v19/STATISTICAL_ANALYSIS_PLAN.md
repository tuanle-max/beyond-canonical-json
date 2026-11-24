# STATISTICAL_ANALYSIS_PLAN — v19 (DRAFT)

- Primary statistic: exact counts (`k/n`) with explicit numerators, denominators, and counting units.
- Per-family disaggregation; distinct experimental units reported separately from repeated occurrences.
- Pair success defined only when both legs are admitted; coverage computed on unique admissible inputs.
- No i.i.d. Bernoulli population bounds from the purposive synthetic corpus; the 1.98% and 7.49%
  figures are arithmetic illustrations only (assumed ICC = 0.1 is not measured).
- Paired differences for matched arms (P04) on identical test units.
- Performance: median + IQR + observed paired per-component overhead; no SLA claim.
- Bootstrap/interval methods, if used, must justify the resampling unit and account for clustering.
- Post-hoc analyses labelled exploratory.
- A missed held-out mutation must never cause case removal.