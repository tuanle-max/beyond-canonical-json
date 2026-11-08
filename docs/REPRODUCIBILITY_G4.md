# REPRODUCIBILITY — G4 bundle

Scope: can every `scripts/*` entry point be re-run, does `report_all.md` regenerate byte-for-byte, and
does the verifier pass? Evidence gathered in this pass (host, Python 3.12.9 venv; the Docker daemon was
**down**, so container-only steps could not be executed here and are marked accordingly).

## 1. Syntax of every script

`py_compile` over all **32** `.py` files in `scripts/` → **0 failures**. (32 `.py`; plus 3 `.sh` and 1 `.js`
which are not Python and were not compiled.)

## 2. Byte-identical regeneration (confirmed this pass)

Each generator was run twice at `--seed 42` (or no seed) and the output hashes compared:

| script | output | rerun |
|---|---|---|
| `gen_j01_holdout.py` | `j01_cases.json`, `j01_summary.json` | **byte-identical** |
| `run_j02_ablation.py` | `j02_ablation.json` | **byte-identical** |
| `run_j03_j04_controls.py` | `j03_controls.json`, `j04_replay.json` | **byte-identical** |
| `tco_model.py` | `tco_model.json`, `tco_model.tex` | **byte-identical** |
| `gen_report_all.py` | `report_all.md` (sha256 `4e07e864…`) | **byte-identical** (run twice) |

`verify_report_all.py` → **106/106 checks passed**.

## 3. Scripts that are NOT byte-identical by design

- `stats_pack.py` — the bootstrap/percentile latency blocks are wall-clock measurements of the machine
  running them (`derived/stats_results.json → provenance.deterministic` says exactly this). Its
  proportion (Clopper–Pearson) blocks are exact functions of the counts and do reproduce; the latency
  blocks do not. This is documented, not a defect.

## 4. Scripts that need an external environment (not re-run in G4)

| script | needs | status in G4 |
|---|---|---|
| `run_experiments.py` | Rust BOO release binary (`crates/boo/target/release/boo`) + frozen vectors; historically run in container `p005` | not re-run (Docker down) |
| `canonlint.py` | python + node + go pins for C3/C4/C5 | not re-run (Docker down) |
| `validate_legacy_chain.py`, `drtea_eq6_repro.py` | the external DR-TEA mainnet CSV / manifest | not re-run (external input) |
| `smoke_js.js` | Node.js | not re-run |
| `env_check.sh`, `new_run.sh`, `seal.sh` | bash + repo conventions | not re-run |

## 5. Frozen generators — must NOT be re-run

`gen_corpus_p02.py`, `gen_golden_vectors.py`, `gen_boo_golden.py`, `gen_salt_fixtures.py`, `mining.py`
produce artifacts pinned in `docs/FREEZE.md` (`corpus_sha`, `golden_v1_sha`, `mining_sha`, salt fixtures).
They are deterministic by construction, but re-running them would rewrite frozen files (AGENTS.md R6), so
they are intentionally excluded from the rerun set.

## 6. Verdict

- Tooling reproducibility: **PASS** for every deterministic generator (7 files byte-identical across runs).
- Report reproducibility: **PASS** (`report_all.md` byte-identical; verifier 106/106).
- Honest caveats: the latency numbers are machine-dependent by design; the container-dependent
  experiments and the frozen generators were not re-executed here.
