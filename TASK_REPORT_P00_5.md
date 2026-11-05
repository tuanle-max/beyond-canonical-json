# TASK_REPORT — P00.5 (conformance smoke re-run on Linux + clean TeX build)

| field | value |
|---|---|
| Task | **P00.5** (final task of phase P00) |
| Date (UTC) | 2026-11-05 |
| Branch | `exp/p00` (base `90eab13`) |
| Status | **PASS** — A1, A3, A4 met; **A2 PASS with a page-count warning** (14 pages > 12, Lead to decide) |

## 1. Linux host (BƯỚC 1)

No native Linux box, but **Docker with a Linux daemon is available on the Windows host**, so a
disposable Ubuntu 24.04 container was used (repo bind-mounted at `/repo`, so all evidence lands
directly in the repository).

| tool | version | note |
|---|---|---|
| python3.12 | 3.12.3 | system python |
| node | v20.20.2 | installed from the official Node 20 tarball (Ubuntu's apt node was 18) |
| npm | 10.8.2 | bundled with Node 20 |
| go | go1.22.2 linux/amd64 | apt `golang-go` |
| rustc / cargo | 1.75.0 | apt `rustc` + `cargo` (needed for `env-check`'s 8 tools) |
| git | 2.43.0 | `safe.directory /repo` set for the bind mount |
| make | GNU Make 4.3 | — |
| pdflatex | pdfTeX 3.141592653-2.6-1.40.25 (TeX Live 2023/Debian) | apt TeX Live |
| pdfinfo | poppler | page count |

`make env-check` → **`env_check: OK — 8/8 tools present`**, exit 0 (BƯỚC 1.4).
Python env: `/tmp/venv` from `pins/requirements.in` → `rfc8785 0.1.3`, `jsonschema 4.26.0`
(the Windows `.venv` was never touched; the smoke target accepts `VENV_BIN=`).

## 2. Smoke re-run + cross-platform comparison (BƯỚC 2 / A1)

```
bash scripts/new_run.sh P00.5-smoke make smoke VENV_BIN=/tmp/venv/bin
→ 20/20 byte-identical (py==js==go)      exit_code=0
```

| leg | sha256 on Linux | vs Windows 15:36Z `a7654a53…89985` |
|---|---|---|
| `logs/smoke/py.raw` | `a7654a536e791c761bb43ccabce3e5a735f66c6c192ff7bb9623586759589985` | **MATCH** |
| `logs/smoke/js.raw` | `a7654a536e791c761bb43ccabce3e5a735f66c6c192ff7bb9623586759589985` | **MATCH** |
| `logs/smoke/go.raw` | `a7654a536e791c761bb43ccabce3e5a735f66c6c192ff7bb9623586759589985` | **MATCH** |

`runs/20261105T181958Z_P00.5-smoke/` holds `run.log` (exit_code=0, finished 18:20:05Z) and
`output_sha256.txt`; the manifest row records the exact command
(`make smoke VENV_BIN=/tmp/venv/bin`) and the sha256 of the log
(`94fe40c45cc1aed1f476365a806293965bbfa108a3b44e3f1e58f2547d0c8993`).

**Verdict (BƯỚC 2.3):** *Linux re-run confirmed: identical output, Windows App Control caveat
resolved* — three independent implementations agree byte-for-byte **across operating systems**.

### Why Linux (S1 on Windows, resolved)

The earlier Windows attempt in this phase confirmed the block is still in force:

```
$ ./logs/smoke/go-smoke.exe scripts/fixtures/smoke_docs.json     # bash
/usr/bin/bash: line 1: ./logs/smoke/go-smoke.exe: Permission denied        (exit 126)

$ cmd /c "logs\smoke\go-smoke.exe scripts\fixtures\smoke_docs.json"
'C:\...\logs\smoke\go-smoke.exe' was blocked by your organization's Device Guard policy.
Contact your support person for more info.
```

A **freshly built** binary (`go build -o %TEMP%\p005\smoke_p005.exe ./smoke`, build exit 0) was
blocked identically, so it is a host policy, not a stale artifact. Running the Go leg on Linux
sidesteps it entirely — no code change, no formula change, same bytes.

## 3. Clean TeX build (BƯỚC 3 / A2)

Platform: **the same Ubuntu 24.04 container** (TeX Live 2023), which also gave the `pdfinfo` used
for the page count. Invocation note: `TEXINPUTS="tex//:"` was exported so `\documentclass{llncs}`
finds `tex/llncs.cls` — the Makefile target itself was not modified.

| attempt | failure | fix | result |
|---|---|---|---|
| 1 | `! LaTeX Error: File 'binhex.tex' not found` | `apt-get install texlive-plain-generic` | fail |
| 2 | `! I can't find file 't1xtt'` (newtx typewriter, T1) | `apt-get install texlive-fonts-recommended` | fail |
| 3 | `! I can't find file 'ts1-qtmr'` (TeX Gyre Termes, TS1) | `apt-get install tex-gyre` | **PASS** |

Retry 3 succeeded within the S3 budget (three package-install retries).

```
$ TEXINPUTS="tex//:" make build-tex
Output written on tex/build/manuscript.pdf (14 pages, 264264 bytes).
texbuild_exit=0
```

| item | value |
|---|---|
| exit code | **0** |
| pages | **14** (`pdfinfo … | grep Pages`) |
| page size | 612 × 792 pt (letter) |
| PDF | `tex/build/manuscript.pdf`, 264 264 bytes |
| **PDF sha256** | `fb42aa8296b3a3737de2cbe24bb117b6dc9e0d4bbacdbab8fec766df0cd620cb` |
| warnings | 5 × overfull box; citation warnings (`drtea`, `drtealncs`, `b2`, `andrian26`, `rfc8785` undefined) |

### ⚠ Warning: 14 pages > 12 (S4 — Lead decision, not a stop)

The build is clean (exit 0) but the PDF is **14 pages**, two over the ≤ 12 target. Two observations
for your decision:

1. No `\bibliography` run was performed (no `.bib`/`.bbl` in the repo), so the reference list is
   missing from this PDF — a full bibtex pass would normally *add* pages, making the overrun larger,
   not smaller.
2. Page decisions are content decisions, so the agent did not touch `tex/*` (forbidden, and Lead-owned).

## 4. Acceptance

| ID | result |
|---|---|
| **A1** Linux `make smoke` exit 0, 20/20 byte-identical, digest matches the Windows 15:36Z run | **PASS** — exit 0, 20/20, all three legs `a7654a53…89985` |
| **A2** TeX build PASS, ≤ 12 pages (else warning) | **PASS (build)** / **WARNING (14 pages)** — see §3 |
| **A3** `docs/LINUX_SMOKE_CONFIRMATION.md` exists and is committed | **PASS** — `docs(linux-smoke)` commit |
| **A4** no forbidden file touched | **PASS** — see §6 |

## 5. Artefact digests

| artifact | sha256 |
|---|---|
| `tex/build/manuscript.pdf` (git-ignored build artefact) | `fb42aa8296b3a3737de2cbe24bb117b6dc9e0d4bbacdbab8fec766df0cd620cb` |
| `runs/20261105T181958Z_P00.5-smoke/run.log` | `94fe40c45cc1aed1f476365a806293965bbfa108a3b44e3f1e58f2547d0c8993` |
| canonical smoke payload (each leg) | `a7654a536e791c761bb43ccabce3e5a735f66c6c192ff7bb9623586759589985` |

## 6. Files touched (A4 accounting)

| file | status |
|---|---|
| `docs/LINUX_SMOKE_CONFIRMATION.md` | new (BƯỚC 4) |
| `runs/20261105T181958Z_P00.5-smoke/run.log`, `…/output_sha256.txt` | new (run evidence) |
| `runs/manifest.csv` | one row appended by `scripts/new_run.sh` (R4) |
| `TASK_REPORT_P00_5.md` | new |
| `logs/env_versions.txt` (git-ignored) | regenerated by `make env-check` **on Linux**, so it now lists the Linux toolchain |
| `tex/build/*` (git-ignored) | build artefact |

Untouched: `schema/*`, `vectors/*` (golden file still `0785c6cc…`, read-only), `pins/*`,
`scripts/gen_*`, `py/canon/hashing.py`, `crates/boo/*`, `docs/EXPERIMENT_PROTOCOL.md`,
`docs/business_rules.md`, `docs/SCHEMA_TRACE.md`, `docs/FREEZE.md`, `AGENTS.md`, `CODEOWNERS`,
`Makefile`, and all of `tex/*` (source), `py/canon/tests/*`.

## 7. RECOMPUTE (Lead's self-check)

```bash
# A1: re-run the smoke gate on any Linux host (Docker recipe in docs/LINUX_SMOKE_CONFIRMATION.md)
sha256sum logs/smoke/{py,js,go}.raw
#   all three must print a7654a536e791c761bb43ccabce3e5a735f66c6c192ff7bb9623586759589985
grep -c PASS runs/20261105T181958Z_P00.5-smoke/run.log     # 20
tail -2 runs/manifest.csv                                   # P00.5-smoke row + log sha256

# A2: rebuild the PDF on Linux with the packages listed in §3
mkdir -p tex/build && TEXINPUTS="tex//:" make build-tex     # exit 0
pdfinfo tex/build/manuscript.pdf | grep Pages               # 14
sha256sum tex/build/manuscript.pdf                          # fb42aa82… (timestamps make this rebuild-specific)

# A3: confirmation file
ls -l docs/LINUX_SMOKE_CONFIRMATION.md

# invariants untouched
sha256sum vectors/golden_v1.json                            # 0785c6cc… (frozen)
make test                                                   # 13 passed
```

## 8. Handoff

* **Windows App Control caveat closed**: the Go leg runs and reproduces the exact bytes on Linux;
  the Windows block is a host policy (Device Guard), documented, and no longer blocks the phase.
* **Open for the Lead**: the 14-page overrun (A2 warning) — content decision; and CR-0005 (synthetic
  manifest) now has its Linux-side mechanism proven, so a real mainnet manifest can be validated the
  same way the moment it is supplied.
* Phase P00 deliverables are complete; `docs/FREEZE.md` still has five `pending` hashes that only the
  Lead can freeze at the P00 close-out.

