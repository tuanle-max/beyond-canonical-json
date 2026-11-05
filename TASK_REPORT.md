# TASK_REPORT — P00.1 (bootstrap: repo skeleton, agent contract, protocol skeleton)

| field | value |
|---|---|
| Task | **P00.1** (first task of phase P00) |
| Date (UTC) | 2026-11-05T14:54Z |
| Agent | implementation agent under `AGENTS.md` contract v1 (execute, not design) |
| Repo root | `C:\Users\lemin\OneDrive\Desktop\Research\SCI-2027` (is the repository root) |
| Branch state | `main` (1 commit) + `exp/p00`; **no tags** |
| Verdict | skeleton **PASS** (A1, A2, A4, A5, A6 = PASS; A3 = PASS on python/rust, **1 sub-item blocked** = npm pin, see CR-0001) |

Scope honoured: repository frame + environment only. No golden vectors, no schema content, no
mutators, no BOO logic, no experiment scripts, and **no `[TBD]` of the manuscript was filled**.

---

## 1. Toolchain matrix (source: `logs/env_versions.txt`, produced by `make env-check`)

| tool | version | resolved path |
|---|---|---|
| python3 | Python 3.12.9 | `C:\Users\lemin\AppData\Local\Programs\Python\Python312\python3.exe` |
| node | v24.14.0 | `C:\Program Files\nodejs\node.exe` |
| npm | 11.9.0 | `C:\Program Files\nodejs\npm` |
| go | go1.27.3 windows/amd64 | `%LOCALAPPDATA%\Programs\go\bin\go.exe` |
| rustc | rustc 1.99.1 (58cf8f9c3 2026-10-13) | `C:\Users\lemin\.cargo\bin\rustc.exe` |
| cargo | cargo 1.99.1 (5f94df478 2026-08-27) | `C:\Users\lemin\.cargo\bin\cargo.exe` |
| git | git version 2.53.0.windows.2 | `C:\Program Files\Git\mingw64\bin\git.exe` |
| pdflatex | MiKTeX-pdfTeX 4.23 (MiKTeX 25.12) | `%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe` |

`make` is also required to drive the repo: **GNU Make 4.4.1** (winget `ezwinports.make`).

## 2. Environment provisioning (this is S1 territory — resolved without admin rights)

| missing at start | action taken | result |
|---|---|---|
| `python3` (only a Microsoft Store alias stub was on PATH) | created `python3.exe` alias next to the real Python 3.12.9 install and put that directory first in the **user** PATH | `python3 --version` → Python 3.12.9 |
| `go` | downloaded the official `go1.27.3.windows-amd64.zip` and extracted to `%LOCALAPPDATA%\Programs\go`; user PATH entry | `go version` → go1.27.3 |
| `rustc` / `cargo` | `winget install Rustlang.Rustup` (silent, per-user) | cargo/rustc 1.99.1; `cargo build` clean |
| `pdflatex` | `winget install MiKTeX.MiKTeX` (silent, per-user, auto-install of packages on demand) | MiKTeX-pdfTeX 4.23 |
| `make` | `winget install ezwinports.make` (silent, per-user) | GNU Make 4.4.1 |

Network reachability was verified before installing: `pypi.org` 200, `registry.npmjs.org` 200,
`static.rust-lang.org` 200 → S2 did not trigger.

## 3. Commands executed (all from the repo root unless stated)

```powershell
# --- repo + tree ---
git init -b main
"%USERPROFILE%\.cargo\bin\cargo.exe" init --lib --name boo --vcs none crates/boo
# dirs: docs tex schema vectors pins crates/boo py/canon scripts configs raw derived logs runs
# .gitkeep in vectors/ configs/ raw/ derived/ logs/; empty py/canon/__init__.py

# --- python environment (spec 4.1 / 4.2) ---
py -3.12 -m venv .venv                       # Python 3.12.9 (Windows venv layout: .venv\Scripts)
.\.venv\Scripts\python.exe -m pip install -r pins/requirements.in
#  -> installed colorama-0.4.6 hypothesis-6.170.14 iniconfig-2.3.1 packaging-26.3 pluggy-1.7.0
#     pygments-2.21.0 pytest-9.2.0 rfc8785-0.1.3 sortedcontainers-2.4.0
.\.venv\Scripts\python.exe -c "import rfc8785; print(rfc8785.dumps({'b':1,'a':[1,2]}))"
#  -> rfc8785 OK 0.1.3 / b'{"a":[1,2],"b":1}'

# --- node pins (spec 4.3) ---
npm install --prefix pins
#  -> FAIL EINVALIDPACKAGENAME (see §9 + docs/CHANGE_REQUEST.md CR-0001)

# --- rust crate (spec 4.4) ---
cd crates/boo; cargo build
#  -> Compiling boo v0.1.0 ; Finished `dev` profile ... (target/debug/libboo.rlib)   [clean]

# --- go toolchain only (spec 4.5) ---
go version                                    # go version go1.27.3 windows/amd64
#  module NOT resolved: pins/go.mod.template still carries <COMMIT_PIN_TBD@P00.2>

# --- env snapshot (spec 4.6) ---
make env-check                                # env_check: OK — 8/8 tools present ; exit 0

# --- script validation ---
bash scripts/seal.sh vectors                  # ran twice -> identical hash (determinism)
bash scripts/seal.sh docs
bash scripts/seal.sh scripts
bash scripts/new_run.sh <task> <cmd...>       # exercised in a scratch copy (§8), manifest row OK
make smoke                                    # implemented @P00.2
```

## 4. Acceptance

| ID | check | evidence | result |
|---|---|---|---|
| A1 | tree matches spec 100% | §5 tree + per-file sha256 in §6 | **PASS** |
| A2 | `make env-check` exit 0, 8 tools in `logs/env_versions.txt` | `make env-check` → `env_check: OK — 8/8 tools present`, `exit=0`; §1 table lists all 8 | **PASS** |
| A3 | `rfc8785` import OK; cyberphone 1.0.4 present; `cargo build` clean | `import rfc8785` → 0.1.3 OK; **npm pin BLOCKED** (CR-0001); `cargo build` → Finished clean | **PARTIAL — python+rust PASS, node BLOCKED** |
| A4 | `main` ≥1 commit, `exp/p00` exists, no tag | `git log --oneline main`; `git branch --list`; `git tag -l` (empty) | **PASS** |
| A5 | `runs/manifest.csv` header exact; 3 scripts executable | header compared byte-for-byte (7 fields / 6 commas); `git ls-files -s scripts` → mode `100755` ×3 | **PASS** |
| A6 | no files outside spec (except `.venv/`, `node_modules/`, `target/`) | §5 tree; `crates/boo/Cargo.lock` and `tex/build/` removed after the probes | **PASS** |

## 5. `tree -L 2`

`tree -L 2` is not available on this host (Windows `tree.com` has no `-L`), so the equivalent
listing was produced with
`find . -maxdepth 2 -not -path "./.git*" -not -path "./.venv*" -not -path "./crates/boo/target*" | LC_ALL=C sort | sed -e "s|[^/]*/|  |g"`:

```
.
  .gitignore
  AGENTS.md
  CODEOWNERS
  Makefile
  README.md
  TASK_REPORT.md
  configs
    .gitkeep
  crates
    boo
  derived
    .gitkeep
  docs
    CHANGE_REQUEST.md
    EXPERIMENT_PROTOCOL.md
    FREEZE.md
    SCHEMA_TRACE.md
    business_rules.md
  logs
    .gitkeep
    env_versions.txt          (git-ignored by design)
  pins
    DIGESTS.json
    go.mod.template
    package.json
    requirements.in
  py
    canon
  raw
    .gitkeep
  runs
    manifest.csv
  schema
    e9_extended.json
    k12_core.json
  scripts
    env_check.sh
    new_run.sh
    seal.sh
  tex
    MISSING_CLS.txt
    manuscript.tex
  vectors
    .gitkeep
```

Depth-3 detail for the two code packages (`find crates py -type f`):

```
crates/boo/Cargo.toml
crates/boo/src/lib.rs
py/canon/__init__.py
```

## 6. sha256 manifest (produced with `sha256sum` / `Get-FileHash -Algorithm SHA256`)

> **Line-ending note (Lead decision, P00.2 sign-off):** `.gitattributes` now enforces LF
> (`* text=auto eol=lf`), so every hash in this report and in `TASK_REPORT_P00_2.md` is the hash of
> the LF content that git stores and that any Linux checkout reproduces. Only `runs/**` (recorded
> evidence quoted in `runs/manifest.csv`) and binary artifacts such as `*.whl` are exempt and keep
> their original bytes.

Required by the task:

| file | sha256 |
|---|---|
| `AGENTS.md` | `22741907802d78da9c06963f00dbfbda8483307299744c7dc4753d03c559d445` |
| `docs/EXPERIMENT_PROTOCOL.md` | `153a25d5d2f25b9b7d4e41139896d14017fe991ba2c5efd4dbd012499c416f3d` |
| `Makefile` | `6f6607d1a265bccf42cdc087f02b8b63b6700e5160455841d88cf7f8abbd3e2c` |

Full skeleton (informational — nothing here is *frozen*; see `docs/FREEZE.md`):

| file | sha256 |
|---|---|
| `README.md` | `bca7da56851127c1a3d6b2073978a7ab71c8b510e90126d1722bb15cd388e228` |
| `.gitignore` | `cb3b36319f171f73121427c4c786ac3fe3aa543f471d46e460551e5e5ad3b32b` |
| `CODEOWNERS` | `6337f38f3e1acdfec087b8bde1fcd1c80714c79c13bcd40b8f536647321757f9` |
| `docs/FREEZE.md` | `15541523a43c63314c9e915d142a764c0b522c316f6e09574ac43c65d4a18aee` |
| `docs/CHANGE_REQUEST.md` | `54d63d4d535a6fc0e64b40abe236d560a3383c721b9d21ad5ed195e26f698174` |
| `docs/SCHEMA_TRACE.md` | `e30f3932408454bc0d0d6a50bbd918cacb5cbd0e6b74865425d6b2c60558e364` |
| `docs/business_rules.md` | `0d2a674d1fa871151021582a917ce4697f8f7b392eba78ae4a9e11c0ade07169` |
| `pins/requirements.in` | `75c2e7eb15fc8ccd1b08a230912ee85d320f54427d81d03f5a40a0411f0f4382` |
| `pins/package.json` | `169bfbc1bf4f4bbccc8b4b960e490fc0f1e2c86b2df755910172072f9f2d150f` |
| `pins/go.mod.template` | `e31b10577ef683d62770493df5f5b323fb5524d87751fc383572b478d757fcf1` |
| `pins/DIGESTS.json` | `a813591ed47ee972cd9788fbdec4bfacc020000b732ebcd913370d7c78082a57` |
| `runs/manifest.csv` | `07a2d253d5df1d95e139b30084850c9c11a626affc56f04d15ff993f03a068cc` |
| `tex/manuscript.tex` | `09dc016d432e7ed7ae2bca43949e3566309752e273b6a2daf6a02ab32c47b41c` |
| `tex/MISSING_CLS.txt` | `8473eeade0b14a20c9bf62f7895f0fd5efdf4b8be69c5aef75c1766802af4bee` |
| `schema/k12_core.json` | `afb1dac14964cd0c133b73dd67e48a9d564d69eea2d42278872fa43f5cb9e56f` |
| `schema/e9_extended.json` | `dbc8719a66b982f4851b23e216f5673ab467f37f68545551d21bd1d83254c150` |
| `scripts/env_check.sh` | `eb8a9ebc5a56c1e46a70af7856b5a7f1b0e5890729c1b2df5f1dabd00648e344` |
| `scripts/new_run.sh` | `823aa26240c031714a2a15efdaf383f85f13bcd1010667a2aeb8ce40a6bd161d` |
| `scripts/seal.sh` | `f48b967d25417b78ed01d304ff83df58fe1fd5868bbedfe9c85b6df79b63e1f7` |
| `crates/boo/Cargo.toml` | `f8fcb0a95b2b7382c7bc72278b83120d918cc479e1b13f25f0f5f4811ee5990d` |
| `crates/boo/src/lib.rs` | `c04c976b49d9540ebad87db788a0887ce2806ffef3f1ea64736bb845e6c7568b` |

Directory seals produced by `bash scripts/seal.sh <dir>` (determinism smoke test, **not** frozen):

| dir | seal |
|---|---|
| `vectors/` | `b48aff936ebd6da1753293041d458bb161551a3472ff62a4578cc05fd02e48bf` |
| `docs/` | `c02d875d5b396e5c08263e0594e9b700b80f35af3e7f399971818f17bb3ae564` |
| `scripts/` | `d28bc16070d4bcfdb41e8bc25c23faf0f8ea7b5487d961cc83ddd3e3a50d92cf` |

## 7. Deviations from the P00.1 spec

**None — the deviation list is empty.**

* The directory tree is exactly the mandated one (no branch added or removed), and every file
  listed in the task exists with the mandated content.
* No golden vector, schema content, mutator, BOO logic or experiment script was written.
* No `[TBD]` in the manuscript or the protocol skeleton was filled; the protocol keeps
  `TO FREEZE @P00/P01` in all 10 sections, `docs/SCHEMA_TRACE.md` keeps `TO FILL @P00.3`, and
  `docs/business_rules.md` keeps `AUTHOR: Lead — AGENT MUST NOT EDIT`.
* `pins/package.json` was written **verbatim** as specified even though it does not resolve
  (see §9 / CR-0001): the agent does not silently "fix" a pin.

## 8. Environment adaptations (platform-forced, outside repo content — not spec deviations)

1. **Python entry point / venv layout.** Spec 4.1/4.2 assumes `python3.12 -m venv .venv` and
   `.venv/bin/pip`. This host has Python 3.12.9 but not as `python3.12`, and Windows venvs use
   `.venv\Scripts\`. Used `py -3.12 -m venv .venv` and `.venv\Scripts\python -m pip`. The
   `Makefile` `venv` target encodes this via `PYTHON ?= py -3.12` / `VENV_BIN ?= .venv/Scripts`
   on Windows and `python3.12` / `.venv/bin` elsewhere.
2. **Recipe shell on Windows.** `C:\WINDOWS\system32\bash.exe` on this host is a WSL relay stub
   and there is no WSL distribution installed, so the first `make env-check` failed with
   `<3>WSL (9 - Relay) ERROR: CreateProcessCommon:800: execvpe(/bin/bash) failed: No such file
   or directory`. GNU make resolves its recipe shell by searching `PATH`, and `system32`
   precedes every user entry, so the Makefile prepends Git for Windows' bash inside the
   `ifeq ($(OS),Windows_NT)` block (`export PATH := C:/PROGRA~1/Git/bin;$(PATH)` plus
   `SHELL := C:/PROGRA~1/Git/bin/bash.exe`). After that, `make env-check` → `exit 0`.
   **The recipe lines themselves stay exactly as specified** (`bash scripts/env_check.sh`,
   `pytest -q py/`, `pdflatex -halt-on-error -output-directory tex/build tex/manuscript.tex`,
   `bash scripts/seal.sh`).
3. **`make test` needs the venv.** `pytest` lives in `.venv`; the target is the specified
   `pytest -q py/`, so it must run with the venv activated. Today it exits **5**
   (`no tests ran in 1.98s`) because `py/canon/` holds only an empty `__init__.py` — tests are
   P00.2+ material.
4. **`tree -L 2` substitute.** Windows `tree.com` has no `-L`; the listing in §5 is the
   documented `find … | sort | sed` equivalent.
5. **`make build-tex` cannot pass at P00.1** and that is expected, not a defect: `tex/manuscript.tex`
   is the mandated one-line stub and `tex/llncs.cls` is absent (S3). During the probe pdflatex
   stopped at its error prompt; such runs must be non-interactive (stdin closed or
   `-interaction=nonstopmode`).
6. **Script smoke tests were run outside the repo.** `new_run.sh` and the determinism check of
   `seal.sh` (same tree hashed twice → identical value) were executed against a scratch copy
   under `%TEMP%\canon-drift-scripttest` (with `scripts/`, `runs/`, `data/`) so that no synthetic
   row would pollute the real `runs/manifest.csv`; the repo copy of `seal.sh` was additionally
   run on `vectors/`, `docs/`, `scripts/` (hashes in §6).

## 9. Blocked / open items (escalations)

| id | item | evidence | owner |
|---|---|---|---|
| CR-0001 | `pins/package.json` pin `cyberphone/json-canonicalization@1.0.4` is not resolvable | `npm install --prefix pins` → `npm error code EINVALIDPACKAGENAME … name can only contain URL-friendly characters` (log `%TEMP%\npm-pins-install.log`, npm debug log `C:\Users\lemin\AppData\Local\npm-cache\_logs\2026-11-05T14_43_10_628Z-debug-0.log`); registry search shows cyberphone only publishes `cbor-object`, `cbor-core` | **Lead** (decision) |
| S3 | `tex/llncs.cls` + `tex/splncs04.b4` missing | `tex/MISSING_CLS.txt`; nothing was downloaded (forbidden) | **Lead** (place files) |
| P00.2 | Go commit pin still `<COMMIT_PIN_TBD@P00.2>`; module intentionally not resolved (spec 4.5) | `pins/go.mod.template` | next task |
| P00.2 | `pins/DIGESTS.json` is the empty backlog skeleton `{"python":{},"node":{},"go":{},"rust":{},"container":{}}` | `pins/DIGESTS.json` | next task |
| — | all six `docs/FREEZE.md` hashes stay `pending`; **no tag was created** (tagging happens only after the Lead signs P00 acceptance) | `git tag -l` → empty | **Lead** (sign-off) |

## 10. Handoff / next-task hooks

* Commit on `main`: `chore(bootstrap): repo skeleton, agent contract, protocol skeleton (P00.1)`
  (single commit; retrieve its id with `git log -1 --format=%H main`). Working branch `exp/p00`
  was created from it.
* Placed by the Lead before P00.2 can finish: `tex/llncs.cls`, `tex/splncs04.b4`, the real
  `tex/manuscript.tex`, the decision on **CR-0001**, and the P00 acceptance signature that
  replaces the `pending` values in `docs/FREEZE.md`.
* P00.2 entry points: resolve the py/node/go/rust duplicate-implementation pins, populate
  `pins/DIGESTS.json`, implement `make smoke`, and switch `make test` from "no tests" to a real
  test suite.

> **Post-P00.3 note:** `docs/CHANGE_REQUEST.md`, `docs/SCHEMA_TRACE.md`, `pins/requirements.in`, `pins/DIGESTS.json`, `schema/k12_core.json`, `schema/e9_extended.json` (and the `docs/` + `scripts/` directory seals) changed in P00.3. The values above describe this task's own sign-off state; current values and the old -> new mapping are in `TASK_REPORT_P00_3.md` §11.
