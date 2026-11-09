# R10 — Targeted Data Extraction Report

Deterministic extraction over existing artifacts at the audited commit. **No new experiments were run; no files under `derived/results/` or `EVIDENCE_BUNDLE_G1_R2/` were modified; no proofs were regenerated.** Reproduce with `python3 scripts/r10_extract.py`.

## Sources (read-only)

- `derived/stats_results.json` (`e5_overhead_scalability`)
- `derived/results/j01_summary.json` (`per_family`)
- `EVIDENCE_BUNDLE_G1_R2/proofs/merkle_proof_traces.json`
- `EVIDENCE_BUNDLE_G1_R2/REPLAY_220_BYTE_COMPARISONS.csv`

## E1 — v1 vs v2 overhead delta (batch_size = 5000)

| profile | mean_s | us/event | peak_MiB |
|---|---|---|---|
| v1 | 0.892937774 | 178.588 | 2.782 |
| v2 | 1.184002628 | 236.801 | 2.782 |

- delta_us_per_event = **58.213 us**  (v2 - v1)
- pct_increase = **32.5963%**  (100 * delta / v1)
- Output: `docs/V1_V2_OVERHEAD_DELTA.csv`

## E2 — J01 per-family breakdown

Each of the five fault families: 30 equiv pairs, 30 non-eq pairs, 0 equiv failures, 0 unsafe collapses, **0 ambiguous** (ambiguous faults are a separate cohort). Across the 5 families: 150 equiv, 150 non-eq, 0 failures, 0 collapses, 0 ambiguous-rejected.
The **Ambiguous cohort** holds 30 genuinely ambiguous cases, all fail-closed (`ambiguous_accepted = 0`).
- Output: `docs/J01_PER_FAMILY_BREAKDOWN.csv`

## E3 — Cluster-adjusted conservative bound

DEFF = 3.9, n_eff = 38.4615 (~38.5); one-sided 95% upper bound for 0/38.4615 = **7.49%**. **Actual ICC is unknown (0.1 assumed).**
- Output: `docs/CLUSTER_ADJUSTED_BOUND.md`

## E4 — Manifest scope limitation

Authored in `docs/MANIFEST_SCOPE_LIMITATION.md` (T_S handles more than the 3-rule M_sem).

## E5 — G2 cohort breakdown

70 proof traces: equivalent=50, profile-mismatch=10, regression=10; ambiguous=0, non-equivalent=0. Non-equivalent distinctness: 100 distinct canonical digests over 100 legs (50 pairs x 2) = expected 100.
- Output: `docs/G2_COHORT_BREAKDOWN.csv`
