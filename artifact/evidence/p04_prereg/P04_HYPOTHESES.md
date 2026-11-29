# P04 Hypotheses (preregistered)

H1 (increment): A2 strictly improves fault detection over A1 (McNemar paired) without degrading benign admission.
H2 (profile): A2 detects wrong-semantic-profile faults that A1 cannot (A1 has no profile binding).
H3 (construction): A2 detects construction-mismatch faults.
H4 (transformation): A2 detects semantic-transformation-regression faults.
H5 (encoding/batch): A2 detects encoding/batch-regression faults.
H6 (alarm validity): A2 emitted alarms correspond to actual injected divergence (not passive output difference).
H7 (usefulness): A2 is strictly better than reject-all on precision/recall/F1 and benign admission.
Each hypothesis is two-sided where applicable and tied to P04_METRIC_DICTIONARY.yaml / P04_TEST_MATRIX.csv.
