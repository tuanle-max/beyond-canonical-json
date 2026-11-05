# canon-drift

Experiment campaign repository for the manuscript **"Same Event, Two Roots: Canonicalization
Drift as an Integrity Threat in Tamper-Evident Commitment Pipelines"** (SCI-2027 / Springer LNNS).

Current state: **P00.1 — bootstrap** (repository skeleton + base environment only).
No golden vectors, no schema content, no mutators, no BOO logic and no experiment scripts exist yet.

## Read first

* **`AGENTS.md`** — the binding agent contract (v1). Implementation agents execute, they do not
  design the science. Read it before any other action.
* **`docs/FREEZE.md`** — which artifacts are frozen and which hashes are still `pending`.
* **`docs/EXPERIMENT_PROTOCOL.md`** — single source of truth (SSOT) skeleton, 10 sections.
  Sections still open are marked `TO FREEZE @P00/P01`.
* **`docs/business_rules.md`** — authored by the Lead; agents must not edit it.
* **`docs/CHANGE_REQUEST.md`** — the only legitimate channel for spec ambiguity.

## Layout

| Path | Purpose |
|---|---|
| `docs/` | protocol (SSOT), freeze table, change requests, schema trace |
| `tex/` | manuscript source (`llncs.cls` + `splncs04.b4` must be supplied by the Lead) |
| `schema/` | K12 core + E9 extended JSON Schemas (content lands @P00.3) |
| `vectors/` | golden vectors (`golden_v1.json` lands @P00.4, then read-only) |
| `pins/` | dependency pins + `DIGESTS.json` digest backbone |
| `crates/boo/` | Rust BOO crate (empty lib) |
| `py/canon/` | Python `canon` package |
| `scripts/` | `env_check.sh`, `new_run.sh`, `seal.sh` |
| `configs/` | run configs `E*.yaml` (from P03) |
| `raw/` | **append-only** raw measurements |
| `derived/` | derived tables |
| `logs/` | run logs (`logs/env_versions.txt` is the environment snapshot) |
| `runs/` | `runs/<run_id>/` per-run dirs + `runs/manifest.csv` |

## Quickstart

```bash
make setup       # venv + python pins, npm pins, rust crate build
make env-check   # writes logs/env_versions.txt, exit 1 if a toolchain is missing
make test        # pytest -q py/   (activate .venv first)
make build-tex   # pdflatex ... tex/manuscript.tex (needs llncs.cls from the Lead)
make seal DIR=   # deterministic hash of a directory (see scripts/seal.sh)
```

Per-run execution goes through the manifest-backed runner:

```bash
bash scripts/new_run.sh P00.2 <command ...>
```

which creates `runs/<run_id>/`, tees the log, and appends a row to `runs/manifest.csv`.
