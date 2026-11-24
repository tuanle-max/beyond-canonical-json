# EXPERIMENT_PROTOCOL — BCJ v19 (DRAFT — pending Experiment/Author Lead approval at P00 gate)

Source-of-truth manuscript: `tex/v18.tex` (sha `68d8c560…`). Historical campaign frozen at commit
`afe99dc`. This protocol pre-registers the v19 additional campaign addressing reviewer requirements
R1–R6. No held-out execution may occur before `protocol_approved == true`.

## Preregistered units and arms
- Reuse the 330 J01 test units + 30 CR-0006 logs (archived regression corpora, not new holdouts).
- New held-out: ~140 units = P04 (100) + P05 (40), plus independent boundary/KAT/batch/performance runs.
- Arms: A0 (raw JCS, historical diagnostic), A1 (frozen typed contract + JCS, matched baseline),
  A1+pid, A1+CI, A2 (integrated `CL`), B-REJECT-ALL, B-CONSTANT (degenerate controls).
- Two semantic implementations: A = Python (reuse `jcommon`/`py.canon`), B = Go (independent).

## Preregistered decisions (to be locked before each phase)
- P01: partition every input into D_K+/D_K−/D_K?; record per-leg admission + reason code.
- P02: K-v2 contract (timestamp/amount/unicode/null/alias), manifest `pid_sem_v2`, locked labels.
- P03: stage-wise comparison L0–L7; batch sizes {1,2,3,4,5,7,8,16,31,32}; independence boundary.
- P04: fault taxonomy + configuration/evaluation vector separation; matched A1 vs A2; detector vs
  divergence distinction; batch sizes {100,1000,5000}, 3 warm-up + 10 measured runs.
- P05: leaf v3 (`0x00||0x03||pid_sem_v2||construction_digest||bytes`); Ed25519 synthetic checkpoint;
  40-unit test matrix; coordinated-substitution negative control.
- P06: construction A (campaign) vs B (repository) byte formulas; 0/30 vs 30/30 replay.
- P07: clean-room Docker replay; independent metric verifier; mutation tests; claim matrix.

## Quality gates
Each phase emits REPORT.md, status.json, SHA256SUMS, RUN_MANIFEST.json, commands.log,
environment.json, raw/, derived/, tests/. Phase handover requires Experiment Lead (+ Author Lead
where domain semantics are involved) approval. A negative-but-correct result is reported as
`EXECUTION_PASS / SCIENTIFIC_TARGET_NOT_MET`, never re-labelled as success.

## Statistical policy
Exact numerators/denominators as primary statistic; per-family results; separate unique units vs
occurrences; no population bounds from purposive synthetic samples; no i.i.d. Bernoulli
extrapolation; performance reported as median/IQR; post-hoc analysis labelled exploratory.

## Blocking open issues
See `OPEN_ISSUES.md` (SSOT drift, per-leg logs, JS/Go pins, G2 counting unit, CR-0006 raw, K-v2,
correlated-specification, 4-byte v_commit).