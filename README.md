# canon-drift — Reproducibility & Usage Guide

This repository is the reproducibility artifact backing the manuscript:

> **"Beyond Canonical JSON: Semantic Interoperability Assurance for Tamper-Evident Commitment Pipelines"**
> (IEEE Access; corresponding author Minh T. Le)

It contains the experiment sources, frozen data products, evidence bundles, and the scripts that
regenerate every number reported in the paper. The audited state is commit **`cdd5283`**
(branch `exp/p02`). Package companion: `Related_experiment.zip`.

---

## 1. Evidence cross-check (manuscript vs artifact)

Every load-bearing number in the manuscript was verified against the frozen artifact listed; all
reproduce deterministically (seed 42).

| Manuscript claim | Artifact | Verified value |
|---|---|---|
| 330-case set (150 eq / 150 neq / 30 ambiguous); 0 eq failures; 0 unsafe collapses; i.i.d. bound 1.98% | `derived/results/j01_summary.json` | 150 / 150 / 30; 0; 0; `cp_upper_equiv_failures = 0.019773` |
| J02 ablation: A0 150/150 disagr., 0/150 collapse, 30/30 accept; A1 0/0/0; pid 20/20+0/20; CI 10/10+0/20 | `derived/results/j02_ablation.json` | exact match |
| J03 profile mismatch 20/20; benign 0/20 | `derived/results/j03_controls.json` | 20/20; 0/20 |
| J04 replay 100/100 root & proof | `derived/results/j04_replay.json` | 100/100; 100/100 |
| G2 140-case replay 220/220 digests; 70/70 proofs; 5/5 tampered rejected; 6/6 KAT | `derived/results/g2_actual_replay_results.json` + `EVIDENCE_BUNDLE_G1_R2/` | 220/220; 70/70; 5/5; 6/6 |
| Merkle root `4d487975…`; pid_sem `d7deab47…`; v_commit `b5642feb` | `EVIDENCE_BUNDLE_G1_R2/proofs/merkle_proof_traces.json` | exact match |
| E5 overhead v1 `0.893 s / 178.6 µs`; v2 `1.184 s / 236.8 µs`; delta `+58.2 µs (+32.6%)`; peak `2.78 MiB` | `derived/stats_results.json::e5_overhead_scalability` | exact match |
| E4 baselines B0/B1/B2 recall 0.5714, B3 0.0, Proposed 1.0; Proposed FPR 0 (two-sided 0.0451) | `derived/results/e4_baselines.json` | 0.571429 / 0.0 / 1.0; 0.045064 |
| Corpus funnel 7900 / 7750 / 7250 / 150 / 500 | `derived/corpus_v1.1.json::funnel` | `{Ngen:7900,Nacc:7750,Neq:7250,Nrej:150,Nund:500}` |
| 200/200 golden vectors (170 OS + 30 manifest) | `vectors/golden_v1.json` | 200 (170 `os-hash` + 30 `manifest`) |
| Decimal boundary validation 8/8 (`2.675→268`, `NaN→reject`, …) | `tests/test_decimal_boundaries.py` | 8 passed |
| Cluster-adjusted bound ≈ 7.49% (ICC=0.1, DEFF=3.9) | `docs/CLUSTER_ADJUSTED_BOUND.md` | 7.49% |
| Mining κ = 0.848927; agreement 0.9175 (367/400) | `derived/stats_results.json::mining` + `derived/mining_raw.csv` | exact match |
| G2 cohort breakdown 50/10/10 traces; non-eq 100 distinct digests | `docs/G2_COHORT_BREAKDOWN.csv` | exact match |
## 2. Repository layout

| Path | Purpose |
|---|---|
| `scripts/` | generators, harnesses, replay pipelines, packers |
| `py/canon/` | Python canonical package (hashing, typed transform, mutators, guard) |
| `crates/boo/` | Rust Business Object Oracle (independent of the mutator stack) |
| `go/smoke/` | Go JCS smoke leg |
| `schema/`, `configs/` | K12 core + E9 extended schemas; profile run configs |
| `vectors/` | frozen golden vectors (`golden_v1.json`) |
| `derived/` | frozen/derived results, corpus, mining, stats |
| `EVIDENCE_BUNDLE_G1_R2/` | self-contained G2 evidence bundle (proofs, KATs, verifier) |
| `docs/` | protocol, freeze table, audit + QA reports, extraction products |
| `tests/` | boundary/regression tests |
| `tex/` | manuscript sources (`MANUSCRIPT_SSOT.tex` IEEE Access; `manuscript.tex` LNNS) |
| `pins/` | dependency pins (`requirements.in`, `DIGESTS.json`, vendored JS canonicalizer) |

## 3. Quickstart (reproduction)

Environment: Python 3.12, Rust (stable), Node (JS JCS leg), Go (Go leg). The only third-party
Python dependency is `rfc8785==0.1.3` (pinned).

```bash
python3.12 -m venv .venv
pip install -r pins/requirements.in     # after activating .venv
make env-check                          # verifies python/rust/node/go toolchains
make test                               # pytest -q py/  (canon package unit tests)
pytest -q tests/test_decimal_boundaries.py   # 8 boundary tests
```

## 4. Regenerating each evidence block

```bash
# J01-J04 semantic simulation + ablation + controls
python scripts/harness_j_block.py
python scripts/run_j02_ablation.py
python scripts/run_j03_j04_controls.py

# G2 byte-level canonicalization + commitment replay + proof export
python scripts/g2_actual_pipeline.py       # -> derived/results/g2_actual_replay_results.json + REPLAY_* CSVs

# Self-contained G2 evidence bundle (proofs, KATs, verifier, SHA256SUMS) + clean-extraction test
python scripts/build_g1_r2_bundle.py

# R10 targeted extraction (overhead delta, per-family, cluster bound, cohort breakdown)
python scripts/r10_extract.py

# E0-E5 corpus/experiment statistics (overhead, mining, proportions)
python scripts/stats_pack.py

# Full report regeneration + verification
python scripts/gen_report_all.py
python scripts/verify_report_all.py
```

The G2 evidence bundle is independently audited in `F9A_MANIFEST_PROOF_AUDIT.md` (Gate F9-A): the
manifest → identifier (`pid_sem=d7deab47…`, `v_commit=b5642feb`) → leaf → root
(`4d487975…`) → proof-verification chain is consistent end-to-end (70/70 positive, 5/5 negative,
6/6 KAT).

## 5. Notable caveats recorded in the manuscript

- **Simulation boundary:** J01-J04 semantic decisions use the authors' `beta_S`/`T_S`
  (`scripts/jcommon.py`); only the G2 canonicalization/commitment leg is independently anchored
  (third-party `rfc8785` + a separately implemented verifier).
- **Statistical boundary:** the 1.98% i.i.d. bound assumes Bernoulli independence; the stratified
  design does not license a deployment-risk interpretation. The cluster-adjusted sensitivity
  (ICC=0.1, DEFF=3.9) widens the illustrative bound to ≈7.49% — the actual ICC is unknown.
- **`M_sem` is a minimal profile:** it names 3 rules; more simulated `T_S` behaviour (null/absent,
  alias, precision, rejection) is not yet in the normative manifest
  (`docs/MANIFEST_SCOPE_LIMITATION.md`).

## 6. Integrity

- `docs/FREEZE.md` lists frozen artifact hashes; `SHA256SUMS.txt` covers the G2 evidence bundle.
- Golden vectors (`vectors/golden_v1.json`) are frozen — do not regenerate or edit.
- All reported numbers are produced by the executed scripts above from seed 42; no value is copied
  from memory.