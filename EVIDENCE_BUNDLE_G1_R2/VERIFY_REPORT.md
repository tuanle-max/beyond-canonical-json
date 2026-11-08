# VERIFY_REPORT — EVIDENCE_BUNDLE_G1_R2

Self-contained, dependency-pinned bundle. To reproduce from scratch:
```
pip install -r dependencies/requirements.txt
python src/g2_actual_pipeline.py      # REPLAY_140/220 + proofs/merkle_proof_traces.json
python src/gen_g1_evidence_bundle.py  # J01_GROUND_TRUTH.csv + J02_ABLATION_RAW.csv
python src/independent_verifier.py --traces proofs/merkle_proof_traces.json \
    --known-answer proofs/known_answer_vectors.json --out proofs/verification_results.json
```
Every file's sha256 is listed in SHA256SUMS.txt. The 70 proof traces are the 70 leaves the G2
actual pipeline committed (50 equivalent a-legs + 10 profile-mismatch + 10 regression); the 20
ambiguous cases fail closed and yield no leaf. The independent verifier (stdlib only) re-derives
proof validity and profile binding and, in the clean-extraction test, reproduces the bundle
byte-for-byte.
