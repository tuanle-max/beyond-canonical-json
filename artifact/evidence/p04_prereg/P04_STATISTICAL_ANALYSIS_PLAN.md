# P04 Statistical Analysis Plan

- Paired A1-vs-A2 via McNemar on per-unit detected/not-detected (two-sided alpha 0.05).
- Per-family TP/FP/TN/FN, precision/recall/F1/FPR with exact counts (report cells, not only ratios).
- Performance: 3 warm-up + 10 measured runs per applicable arm; batches 100/1000/5000; median & IQR.
- Runtime guard overhead reported separately from configuration-time / CI-time overhead.
- Explicitly disclaim production-prevalence interpretation (documented purposive 60/100 proportion).
- Earliest-divergence (L0-L7) per injected unit; UNRESOLVED allowed, never forced.
