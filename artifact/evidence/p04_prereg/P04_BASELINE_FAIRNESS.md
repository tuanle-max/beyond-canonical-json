# P04 Baseline Fairness

A1 is the fairness anchor: typed semantic normalization + JCS (identical to the accepted P03 pipeline).
A2 differs from A1 ONLY in the evaluated assurance mechanisms. Parser/semantics/transform/canonicalization/
construction/inputs/runtime are pinned to the same versions for A1 and A2.

Methodological controls (reject-all, constant-output) bound degenerate detectors and are explicitly NOT
rewarded (reject-all trivially maximizes some detection metrics but fails benign admission/usefulness).

Passive divergence (a stage output that differs) is NOT equated with an emitted detector alarm.
Detector-specific applicability is reported per fault family; common end-to-end assurance outcomes are
reported separately.
