# P00 — Forensic Audit and Experiment Freeze (REPORT)

Run: `P00-R1` · Git commit `afe99dc` (branch `r10-data-extraction`)

## Scope
Establish a verifiable research baseline before any implementation change. P00 is read-only over the
frozen historical campaign; no implementation file was modified and no new experiment data generated.

## P00.1 Repository discovery — DONE
Inventoried 56 claim-relevant historical artifacts (manuscript, frozen results, corpus, golden vectors,
mining, implementations, evidence bundle, docs). Result: **56 / 56 present, 0 missing.** See
`results/P00/ARTIFACT_INVENTORY.csv` and `results/P00/SHA256SUMS`.

## P00.2 Historical claim audit — DONE
Mapped 24 headline numerical claims in v18 to their supporting artifact and recalculation method.
See `results/P00/CLAIM_AUDIT.csv`. Verification statuses: **20 VERIFIED** (independently recomputed or
counted this session), **4 ARCHIVED** (summary matches; raw not re-derived in P00): C01 (20/20
three-backend smoke), C18 (CR-0006 0/30 vs 30/30).

Notable audit findings:
- Aggregate J01/J02 summaries do not disaggregate per-leg admission (`ACCEPT/REJECT/ABSTAIN`) →
  R1 admission metrics require a NEW_LEGACY_REPLAY (OI-02).
- `tex/v18.tex` untracked + `tex/MANUSCRIPT_SSOT.tex` modified → SSOT drift (OI-01).
- The `pid_sem` binds three rule names only; full normative contract K-v2 is not yet approved (OI-06).

## P00.3 Freeze — DONE (pending Author Lead SSOT approval)
Historical artifacts are pinned by SHA-256 in `results/P00/SHA256SUMS`; freeze commit `afe99dc`.
Key hashes reconcile with `docs/FREEZE.md` (protocol `4391bc1d…`, corpus `24053f22…`,
golden `0785c6cc…`). The v19 SSOT (`tex/v18.tex`) is hashed `68d8c560…` but must be committed/refrozen
by the Author Lead before P01 (OI-01).

## P00.4 Preregistration — DRAFT, pending approval
Created `SSOT_LOCK.yaml`, `OPEN_ISSUES.md`, `REQUIREMENTS_TRACEABILITY.csv`, and draft protocol
documents (`EXPERIMENT_PROTOCOL.md`, `METRIC_DICTIONARY.yaml`, `STATISTICAL_ANALYSIS_PLAN.md`,
`BASELINE_FAIRNESS.md`, `THREAT_MODEL.md`, `TEST_MATRIX.csv`). **protocol_approved = false**: the
K-v2 normative contract and several business decisions require Author Lead approval before holdout.

## Acceptance gate — NOT YET PASSED
- [x] Historical artifacts inventoried (56/56).
- [x] Historical claims mapped/statused.
- [x] Historical artifacts hashed/pinned.
- [x] Missing evidence reported (OPEN_ISSUES).
- [ ] Protocol approved (blocked on OI-01, OI-06 — Author Lead).
- [x] No heldout execution occurred (confirmed).

**Next:** Author Lead review of `REPORT.md`, `OPEN_ISSUES.md`, and the draft protocol. P01 must NOT
begin until `protocol_approved == true`.