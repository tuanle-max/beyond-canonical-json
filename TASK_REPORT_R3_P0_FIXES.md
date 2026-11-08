# TASK_REPORT — R3-A / R3-B corrective patches (Senior Editor R4 code audit)

Date: 2026-11-08
Mode: Experiment Lead — Code & Evidence Repair

## Summary

Two `P0` findings from the R4 code audit were corrected:

| id | finding | file | fix |
|----|---------|------|-----|
| P0-01 | monetary normalization used `float` + Python `round()` (binary-float drift + banker's rounding) | `scripts/jcommon.py` | `decimal.Decimal` + `ROUND_HALF_UP`, fail-closed on non-finite/malformed/overflow |
| P0-02 | `pid_sem_32`/`v_commit_4` derived from ad-hoc hardcoded strings | `scripts/g2_actual_pipeline.py` | manifest-based canonical derivation (`rfc8785`-equivalent strict `json.dumps`) |

## R3-A — P0-01 (monetary normalization)

`parse_minor(value, scale)` now converts via `decimal.Decimal(str(value))`, multiplies by
`Decimal(10) ** scale` and rounds `ROUND_HALF_UP`, returning `None` (fail-closed) on:
non-finite inputs (`NaN`, `±Infinity`), `decimal.InvalidOperation`, `decimal.Overflow`, and
malformed strings.

New test: `tests/test_decimal_boundaries.py` (8 cases: `2.675`, `0.005`, `-100.50`, `NaN`,
`Infinity`, invalid strings, scale variants, fixture-unchanged).

Reproduce:
```bash
.venv/Scripts/python.exe -m pytest tests/test_decimal_boundaries.py -q -p no:hypothesispytest
```
Result: **8 passed, exit 0**. (`-p no:hypothesispytest` bypasses the locally AppLocker-blocked
Hypothesis native DLL; unrelated to these tests.)

### No frozen-output drift
The frozen fixtures only contain exactly-representable amounts (`250.00`, `350.00`, `250.0`, …), so
the Decimal rewrite yields byte-identical `J01_GROUND_TRUTH.csv` and `J02_ABLATION_RAW.csv`:
`J01_GROUND_TRUTH.csv` sha unchanged (`acc02eb8…`), `J02_ABLATION_RAW.csv` sha unchanged
(`db322676…`); `raw-vs-aggregate mismatches: none`.

## R3-B — P0-02 (profile-id generation)

`scripts/g2_actual_pipeline.py` now derives the commitment domain-separation parameters from
canonical manifests (Lead directive):

```python
SEM_MANIFEST = {"schema": "drtea-payment", "version": "1.0",
                "rules": ["timestamp-iso8601-utc-required",
                          "amount-decimal-2-round-half-up", "unicode-nfc"]}
VC_MANIFEST  = {"algorithm": "sha256", "tree": "binary", "domain_sep": "0x0002"}
PID_SEM_32   = sha256(canonical(SEM_MANIFEST))          # = d7deab47…
V_COMMIT_4   = sha256(canonical(VC_MANIFEST))[:4]       # = b5642feb
```
`canonical()` = `json.dumps(sort_keys=True, separators=(",", ":"))` (byte-identical to RFC 8785 JCS
for these ASCII manifests). The `profile_mismatch` negative control re-derives the "wrong" pid from
`SEM_MANIFEST` with `version: "2.0"`.

### Impact (values only, not outcomes)
- Merkle root: `13eb20419d5a2622b6506a02be8bb338ae38b761360a6eeb8bc28e66deaae66b`
  → **`4d487975a0e42cef151fade8cdd1836fa1db519b92ebb573847b50b6cdbb4758`**.
- All behavioural metrics unchanged in `derived/results/g2_actual_replay_results.json`:
  220/220 canonical, 50/50 identical, 50/50 distinct, 20/20 fail-closed, 10/10 rejected,
  10/10 detected, 70/70 proof-valid.
- Independent verifier (re-generated bundle): positive **70/70**, negative **0/5**,
  known-answer **6/6**.

### Regenerated artifacts
- `derived/results/g2_actual_replay_results.json` (`.venv/Scripts/python scripts/g2_actual_pipeline.py`)
- `EVIDENCE_BUNDLE_G1_R2/` — `src/g2_actual_pipeline.py`, `proofs/merkle_proof_traces.json`,
  `proofs/known_answer_vectors.json`, `SHA256SUMS.txt` (`.venv/Scripts/python scripts/build_g1_r2_bundle.py`;
  clean-extraction test 7/7 PASS)
- `scripts/build_g1_r2_bundle.py` (KAT `pid_sem_hex`/`v_commit_hex` match the new derivation)
- `docs/G2_R2_VERIFICATION_REPORT.md` (root updated)

### Consistency of the replicas
`scripts/build_g1_r2_bundle.py` and `EVIDENCE_BUNDLE_G1_R2/src/g2_actual_pipeline.py` use the same
manifest derivation, so the committed bundle reproduces byte-for-byte from `fixtures/` (7/7).

## Compliance notes
- **R5 (human review):** P0-02 is a cryptographic/protocol change (leaf domain-separation
  parameters). It is recorded here for Lead review/sign-off before any merge to a frozen artifact.
- **R6 (golden vectors):** `vectors/golden_v1.json` (frozen @P00.4) was **not** opened or changed;
  it belongs to the canon-drift K-12/E9 campaign (`py/canon/hashing.py` `leaf_v2`, no `v_commit_4`),
  which is a different scheme from the J-block replay touched here.
- **R2 (no invented numbers):** every value above is produced by the cited command; the new root and
  pid/vc digests are recomputable with the one-liner in §R3-B.