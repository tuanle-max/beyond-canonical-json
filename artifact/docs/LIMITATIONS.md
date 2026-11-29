# Limitations of this artifact

The manuscript's §Threats to Validity is authoritative. This file states the same boundaries
in the vocabulary of the repository, so that a reader does not mistake a shipped file for a
claim it cannot support.

## 1. Two kinds of evidence are shipped

| Class | What it means | Where |
|---|---|---|
| **Re-executable** | engine + corpus + expected output are all present; `reproduce.py run-python` / `run-docker-go` re-runs the engine and compares field by field | E1 (630), E2 (31), E3 (71), E3A (21), batches (18), membership (5), KAT (10) |
| **Archival** | measured outputs and reconciliation reports are present; the numbers are re-derived from retained records, not re-executed | guard ablation (P04), authorization ablation (P05), stage attribution, the 1,576-observation record reconciliation, the comparator's 788 decisions |

A reviewer who expects every table to be re-executable will be disappointed by design. The
manuscript states this; Table `tab:classes` is the map.

## 2. Why the guard and authorization ablations are not re-runnable here

They were measured under a shared Python orchestration that drove both backends, before the
corrective repair. Re-running them today would measure the *repaired* pipeline, which is a
different object from the one Table `tab:guards` reports. Shipping an orchestration that
silently re-measures a different object would be worse than shipping the archived records.

What *is* shipped: the measured outputs, the objective report, the reconciliation chain, and
the disposition of the historical discrepancies
(`evidence/r1c_closure/HISTORICAL_DISCREPANCIES*.md`).

## 3. Sample sizes and what they support

| Experiment | n | Supports |
|---|---|---|
| Stage attribution | 11 perturbations, 9 matched | a description of observed behaviour, not an estimate of a rate |
| Guard ablation | 100 units per arm, 4 arms, 2 backends | per-arm descriptive counts (45/75/55/85 of 100) |
| Authorization ablation | 40 units per contract, 2 backends | the 15/40 → 40/40 change |
| Comparator boundary scope | 158 | 139/158 admission, 134/158 reason — *supplementary*, explicitly outside the primary population |

No confidence interval or hypothesis test is reported for these, and the artifact does not
compute one. Treat them as descriptive counts over frozen corpora.

## 4. Agreement is not correctness

630/630 cross-implementation agreement bounds common-mode risk. It does not establish that
either implementation is semantically correct in general; both could be wrong together, and
the manuscript says so. The same applies to the 139/158 comparator result: it is a reference
agreement measure, not ground-truth accuracy.

## 5. Environment sensitivity

- Python ≥ 3.13 ships a Unicode database newer than 15.0.0; NFC results for `beneficiary_code`
  can differ. Use 3.12.9 for exact agreement.
- Go results are only equivalent inside the pinned image digest; a newer host toolchain may
  change normalization or encoding behaviour.
- Windows line endings do not affect any check (all comparisons are on parsed values or on
  raw bytes of files that are shipped with their original endings).

## 6. What is absent on purpose

| Absent | Reason |
|---|---|
| `boo` (Go binary, 3.7 MB) | rebuild from source inside the pinned image; shipping a binary is not evidence |
| the superseded canon-drift study (`crates/`, `py/canon/`, `vectors/golden_v1.json`, …) | different study, different schema (v1.1), different metrics (SDR/UCR); it would make the artifact unmappable to any table |
| 21 internal review ZIPs | review process, not evidence; only the Gate05A archive is read by a shipped verifier |
| P04/P05 stub directories that exist but contain no scripts | they were placeholders; the measured outputs live in `results/tables/` and `evidence/` |

## 7. Known cosmetic issues, left unfixed on purpose

- Two per-engine `SHA256SUMS` files in the source study were stale (they listed an excluded
  binary and a pre-repair `boo.py`/`main.go` digest). They were **regenerated** for the
  artifact rather than edited in place, and this is recorded in `SANITIZATION_NOTE.md`.
- Some archived `SHA256SUMS` files reference files that are not shipped (large review
  archives). Those entries are left untouched; `SANITIZATION_NOTE.md` lists which manifests
  are affected and how many entries.

## 8. The sealed Gate05A archive still contains local-path strings

`evidence/BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip` is shipped **byte-exact** because
its contents are the inputs of the commitment-closure check (C13) and of the archival verifiers.
Its 790 members therefore still carry the author's local path strings in 37 places across
28 files (for example `C:\\Users\\<user>\\OneDrive\\Desktop\\...` inside `BUILD_RECORDS.json`,
`EXECUTION_LOCK.json` and three `__pycache__/*.pyc` blobs). It contains **no e-mail address of
any kind** and no third-party personal data. Editing those bytes would invalidate the pinned
closure report and defeat the purpose of a sealed archive, so they are disclosed here instead.
Every file outside the sealed archive is path-clean; see `SANITIZATION_NOTE.md` for the
before/after digests of the 11 files that were rewritten.
