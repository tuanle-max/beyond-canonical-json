# OPEN_ISSUES — v19 campaign (P00)

Each issue blocks a specific downstream phase and requires a named owner and an acceptance condition
before that phase may execute.

## OI-01 — SSOT drift (Author Lead) — blocks P01
`tex/v18.tex` is untracked and `tex/MANUSCRIPT_SSOT.tex` is modified (uncommitted). The v19 SSOT is
ambiguous. **Decision required:** confirm `tex/v18.tex` as the single SSOT, commit/refreeze it, and
record the drift from `MANUSCRIPT_SSOT.tex` in `docs/CHANGE_REQUEST.md`. Acceptance: a single frozen
SSOT hash is approved.

## OI-02 — Per-leg admission logs absent (Experiment Lead) — blocks P01.1/P01.4
`j01_summary.json` is aggregate only; no `ACCEPT/REJECT/ABSTAIN` per leg (`case_id`,`leg_id`, reason
codes). R1 admission metrics (`S_E`, `S_D`, `Cov_U`) cannot be computed from archives. **Decision:**
run P01 as NEW_LEGACY_REPLAY (not ARCHIVED_RECALCULATION). Acceptance: per-leg JSONL generated and
labelled before use.

## OI-03 — Exact JS/Go JCS pins not consolidated (Implementation Agent) — blocks P03/P07
v18 defers exact JavaScript/Go dependency pins. **Decision:** pin and hash `cyberphone` JS and
`jsoncanonicalizer` Go versions into `pins/DIGESTS.json`. Acceptance: digest entries present.

## OI-04 — G2 "100/100 distinct" counting-unit ambiguity (QA Lead) — blocks P00.2 finalization
v18 itself flags whether the 100/100 distinct canonical digests means within-pair distinction vs
global uniqueness. **Decision:** instrument the replay code to report both, then restate the claim.
Acceptance: counting unit explicitly resolved.

## OI-05 — CR-0006 raw reconstruction (Experiment Lead) — blocks P06
The 30 archived log inputs may be insufficient for byte-exact reconstruction of the two constructions.
**Decision:** inventory `derived/legacy_validation_real.csv` fields and `scripts/drtea_eq6_repro.py`
to confirm a complete byte-level formula, else mark P06 BLOCKED. Acceptance: both constructions
byte-specified or P06 declared BLOCKED.

## OI-06 — K-v2 normative contract not yet approved (Author Lead) — blocks P02/P03/P04
The historical `M_sem` names only three rules; field-level applicability, null/absence, alias-conflict,
and precision policy are not normative. **Decision:** Author Lead approves the K-v2 contract decisions
(sign CONTRACT_APPROVAL_RECORD.md). Acceptance: no blocking ambiguity; labels locked before holdout.

## OI-07 — Correlated-specification risk (QA Lead) — informs P03 independence claim
Rust BOO and Python transform share specification authors. The P03 second implementation (Go) must be
isolated from the first transform/oracle and the independence boundary documented; otherwise the
Level-E claim is downgraded.

## OI-08 — Four-byte `v_commit` (not collision-resistant) — flags P05
Historical `v_commit` is a 4-byte prefix. A deployable successor requires a full-length construction
digest (leaf v3). **Decision:** freeze v3 byte layout before P05. Acceptance: `construction_manifest_v3`.