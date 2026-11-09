# F9A_MANIFEST_PROOF_AUDIT — Independent Byte-Level Re-audit of G2 Merkle Proof Evidence

**Commit audited:** `cdd5283` (HEAD -> exp/p02)  
**Auditor role:** QA Auditor & Experiment Lead (Strict Audit Mode)  
**Reviewer gate:** R9 Gate F9-A  
**Constraint compliance:** No files modified; no new experimental data generated; verification performed with Python standard library only (`hashlib`, `json`, `pathlib`, `collections`). All values below were independently recomputed from the artifacts present at `cdd5283`, not copied from any prior report.

---

## Audit summary (machine-readable)

| Check | Result | Status |
|-------|--------|--------|
| TASK-1 Manifest identifiers | PID_SEM_32 == `d7deab47…` ; V_COMMIT_4 == `b5642feb` | PASS |
| TASK-2 Trace composition | 70 traces; cohort eq=50 / pm=10 / rg=10 | PASS |
| TASK-2 Trace fields | All 70 traces share pid/vc/root equal to the manifest-derived values | PASS |
| TASK-3 Positive suite | 70 / 70 genuine traces verified | PASS |
| TASK-3 Negative suite | 5 / 5 tampered traces rejected | PASS |
| TASK-3 Known-answer tests | 6 / 6 (proof + leaf recompute for KAT-1, KAT-2, KAT-3) | PASS |
| **Gate F9-A** | **PASS** | **PASS** |

---

## TASK 1 — Manifest & Identifier Derivation Audit

### Source location
Manifest definitions are in `scripts/g2_actual_pipeline.py` (lines 29–43 at `cdd5283`), mirrored identically in `scripts/build_g1_r2_bundle.py` and `EVIDENCE_BUNDLE_G1_R2/src/g2_actual_pipeline.py`.

### Verified manifest structures (match manuscript exactly)

`M_sem` (Python dict / canonical JSON):
```json
{"rules":["timestamp-iso8601-utc-required","amount-decimal-2-round-half-up","unicode-nfc"],"schema":"drtea-payment","version":"1.0"}
```

`M_commit` (Python dict / canonical JSON):
```json
{"algorithm":"sha256","domain_sep":"0x0002","tree":"binary"}
```

### Independent identifier computation (stdlib only)

Canonicalization used: `json.dumps(m, sort_keys=True, separators=(",", ":")).encode("utf-8")`, then `hashlib.sha256(...)`.

| Identifier | Computed value | Expected (manuscript) | Match |
|------------|----------------|-----------------------|-------|
| `sha256(canonical(M_sem))` (PID_SEM_32) | `d7deab479d10601d1bd5b483e64f5889b97479aa6125f7b08cda8db7e30bd0ab` | `d7deab479d10601d1bd5b483e64f5889b97479aa6125f7b08cda8db7e30bd0ab` | PASS |
| `sha256(canonical(M_commit))` (full) | `b5642febd3d29d2d447c4c69570fed1dbc9b587a743d4fe2b15043aab51dcfd5` | — | — |
| `sha256(canonical(M_commit))[:4]` (V_COMMIT_4) | `b5642feb` | `b5642feb` | PASS |

The source tree was also grepped to confirm all three rule strings (`timestamp-iso8601-utc-required`, `amount-decimal-2-round-half-up`, `unicode-nfc`) appear in `scripts/g2_actual_pipeline.py`: **True**.
---

## TASK 2 — Proof Trace Composition Audit

### Trace source
`EVIDENCE_BUNDLE_G1_R2/proofs/merkle_proof_traces.json` (the exported trace set at `cdd5283`).

### Composition
| Cohort | Count | Notes |
|--------|-------|-------|
| equivalent pairs (representative traces) | 50 | `T_S` normalizes both legs of an equivalent pair to the identical canonical byte string, so only 1 trace per pair is committed (50 traces, not 100). |
| profile-mismatch cases | 10 | commitments exist; binding check rejects incompatible profile. |
| regression cases | 10 | commitments exist; regression detected. |
| ambiguous cases | 0 | fail-closed; no leaf committed (absent from trace set). |
| **Total exported traces** | **70** | — |

### Universal field assertions (all 70 traces iterated)
| Field | Required value | All 70 match? |
|-------|----------------|---------------|
| `pid_sem_hex` | `d7deab479d10601d1bd5b483e64f5889b97479aa6125f7b08cda8db7e30bd0ab` | PASS |
| `v_commit_hex` | `b5642feb` | PASS |
| `root_hash` | `4d487975a0e42cef151fade8cdd1836fa1db519b92ebb573847b50b6cdbb4758` | PASS |

Merkle root equality with the independently recomputed value: **PASS**.

---

## TASK 3 — Independent Verification Re-run

The verifier was re-implemented from scratch (stdlib `hashlib` only; does **not** import `g2_actual_pipeline.py`):
- `verify_proof(leaf, root, path)` recomputes the root bottom-up (`H(sibling + current)` for `L`, `H(current + sibling)` for `R`).
- Profile binding uses recompute-and-compare: `leaf == sha256(0x00 || 0x02 || pid_sem || v_commit || F_Pi)`.

### Results

**Positive suite — 70 genuine traces:** 70 / 70 PASS (recomputed root == `root_hash` and leaf binding == `leaf_hash` for every trace).

**Negative suite — 5 tampered traces (all correctly rejected):**

| Tamper type | Rejected? |
|-------------|-----------|
| `swapped_leaf` (leaf hash replaced with `0*64`) | PASS (rejected) |
| `truncated_proof_path` (last sibling removed) | PASS (rejected) |
| `wrong_root` (root replaced with `f*64`) | PASS (rejected) |
| `wrong_pid_sem` (leaf recomputed with zeroed profile id) | PASS (rejected) |
| `reordered_proof_path` (sibling path reversed) | PASS (rejected) |
| **Total rejected** | **5 / 5** |

**Known-answer tests — 3 hardcoded vectors (KAT-1, KAT-2, KAT-3):** 6 / 6 PASS (each vector verified for both proof-path validity and leaf recomputation).

---

## TASK 4 — Chain-of-custody conclusion

Gate F9-A requirement: prove Manifest -> Identifiers -> Leaf Hashes -> Root -> Proof Verification.

| Link | Evidence at `cdd5283` | Status |
|------|----------------------|--------|
| Manifest `M_sem` | exact JSON in `scripts/g2_actual_pipeline.py` | PASS |
| Identifier `pid_sem_32` | `d7deab47…` (matches manuscript) | PASS |
| Identifier `v_commit_4` | `b5642feb` (matches manuscript) | PASS |
| Leaf hashes | recomputed via `H(0x00||0x02||pid_sem||v_commit||F_Pi)` match `leaf_hash` | PASS |
| Merkle root | `4d487975…` matches trace set root | PASS |
| Proof verification | independent verifier: 70/70 positive, 5/5 negative rejected, 6/6 KAT | PASS |

**Gate F9-A: PASS.** The G2 Merkle proof evidence at commit `cdd5283` is cryptographically consistent end-to-end: the manifest identifiers derive to the published values, all 70 traces carry consistent pid/vc/root fields, and an independent stdlib-only verifier confirms every genuine proof and rejects every tampered variant.

---

*Report generated by independent audit; no repository files were modified and no experimental data was regenerated.*
