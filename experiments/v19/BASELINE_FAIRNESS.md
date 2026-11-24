# BASELINE_FAIRNESS — v19 (DRAFT)

- A1 (contract baseline) and A2 (integrated) must share the identical K, parser, typed transform, JCS
  backend, input corpus, commitment construction, environment, and permitted ancillary inputs.
- The intended difference is the assurance layer only; A2 must not be expected to improve equivalence
  agreement when A1 shares the same transform.
- A0 (raw JCS) is a historical diagnostic, not a fairness arm.
- B-REJECT-ALL and B-CONSTANT validate metric design (reject-all: coverage 0, S_E 0, S_D 0;
  constant: coverage 100%, S_E 100%, S_D 0%, unsafe admission exposed).
- Detector-specific metrics (TP/FP/…) are reported only for arms with a detector; passive root
  divergence is reported separately and never renamed a detector true/false positive.
- Performance timing boundaries are matched (3 warm-up + 10 measured, alternated order, no concurrent
  work, identical inputs and limits).