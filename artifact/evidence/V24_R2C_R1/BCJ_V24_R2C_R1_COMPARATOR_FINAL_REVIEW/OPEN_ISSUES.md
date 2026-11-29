# BCJ-V24-R2C-R1 open issues

1. Original R2C evidence preserved read-only: archive 1615c63333928ef1c734209d4a8256421db48e1eb191f108e6359f8bd705f0ff (identity match), raw observations 0dbf7a813a12c7c40d4978aa8bba5cf658c2a2be81dbe167ae1fda2be71401f4, lock a961699c001c5b2fea389d432fdc4e3dfeb1abc89a51ddf0fca0551ffecbc739.
   The original E1 result remains valid for its measured population; corrected results are reported separately.
2. Corrective scope: F-R2C-01..06 fixed in comparator/conv_engine.py; exact diff in
   comparator/conv_engine.corrections.diff; pre-correction module retained as comparator/conv_engine_r0.py.
3. Suite mapping: the 21-occurrence suite supplied as "R4a 21" is the frozen E3A input set (in_E3A_py.jsonl,
   21 records, matching Go rec_E3A.jsonl); reported as E3A_R4a to make the label difference explicit.
4. Oracle availability: a frozen normative oracle exists only for E1 (J01_INDEPENDENT_EXPECTED.R4A.jsonl).
   No normative oracle file was located for E2, E3, E3A(R4a), TEMPORAL, R5, R5A; those suites are compared with
   the repaired-engine reference outputs only. Reference agreement is NOT oracle agreement.
5. Disagreements are retained in AGGREGATION.json and were not tuned away against expected labels.
6. Non-blinded: the implementation team has previously seen these suites and their expected outcomes.
7. Commitment controls: 10 KATs exercise canonical inputs, leaf digests, ordered roots, empty root, duplicate
   multiplicity and ordering sensitivity. Membership enforcement is NOT implemented or claimed.
8. The comparator computes profile-bound leaf digests: a digest capability, not profile governance.
9. No superiority claim for guard-based regression assurance (C) or reference authorization (D).
10. Out of scope: Go-backed P04/P05, reopening approved Python P04/P05, manuscript edits, release publication.
