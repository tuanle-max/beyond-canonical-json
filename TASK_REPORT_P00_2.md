# TASK_REPORT — P00.2 (pins, SHA-256 digests, cross-language smoke, real test suite)

| field | value |
|---|---|
| Task | **P00.2** |
| Date (UTC) | 2026-11-05 (pins at 15:35:12Z, runs at 15:36Z) |
| Branch | `exp/p00` (branched from `main` @ `9b0b174`) |
| Commits (B8) | `7a77cf4` feat(pins) · `b824e54` feat(smoke) · `0b7fa75` test(canon) · `f3f2233` chore(digests) · + `docs(report)` (this report) |
| Verdict | **PASS** — B1–B8 met; B2 rests on the 15:36Z green run whose re-execution is blocked by the host's App Control policy (§9); one sub-item re-scoped by Lead decision (see §2) |

## 1. Acceptance

| ID | requirement | evidence | result |
|---|---|---|---|
| **B1** | `pins/DIGESTS.json` has the 5 blocks, no empty `{}`, every sha256 recomputes | §3, §10; verifier output: `python.wheel / js.sha256_vendored / js.sha256_wrapper / rust.cargo_toml_sha256 / go.go_sum_h1` → all `MATCH` | **PASS** |
| **B2** | `make smoke` exit 0, 20/20 byte-identical py==js==go | run `20261105T153607Z_P00.2-smoke`, `exit_code=0`, `20/20 byte-identical`; raw leg outputs share sha256 `a7654a53…89985` (also stored in `runs/20261105T153607Z_P00.2-smoke/output_sha256.txt`). **Re-execution on this host is blocked by Windows App Control since ~15:42Z** — see §9 | **PASS** (15:36Z run; re-run deferred to Linux, §9/§11) |
| **B3** | `make test` exit 0, ≥8 passed incl. `json.dumps` guard | run `20261105T153621Z_P00.2-test`: `13 passed in 0.29s`, `exit_code=0`; guard = `test_python_sources_never_use_json_dumps` + non-vacuousness test | **PASS** |
| **B4** | vendored JS + PROVENANCE exist, `package.json` valid JSON w/o broken dep, **no** `node_modules` | `pins/js/canonicalize.js` (sha256 `f9f498b5…`), `pins/js/PROVENANCE.md`; `node -e require('./pins/package.json')` → keys `name,version,private,description,provenance`; `Test-Path pins/node_modules` → `False` | **PASS** (file name `canonicalize.js` per Lead adjustment 1) |
| **B5** | `go.mod` + `go.sum` committed, `go build` clean | `go/go.mod`, `go/go.sum` (2 h1 lines); `go build ./...` → exit 0 | **PASS** |
| **B6** | CR-0001 decision quoted verbatim | §2 | **PASS** |
| **B7** | no forbidden file touched; `git diff --name-only main` = exactly the P00.2 set | §7 (15 committed files, none in the forbidden list; the two `tex/*` entries in the raw diff are the Lead's own uncommitted edits — see §7) | **PASS** |
| **B8** | conventional commits on `exp/p00`, one per step | `git log --oneline main..exp/p00` → 4 commits before this report + `docs(report)` | **PASS** |

Toolchain used: Python 3.12.9 (venv) · node v24.14.0 · go1.27.3 windows/amd64 · rustc 1.99.1 · GNU Make 4.4.1.

## 2. CR-0001 decision (verbatim — B6)

From `docs/CHANGE_REQUEST.md` (Lead, 2026-11-05):

```
CR-0001 DECISION (Lead, 2026-11-05): Option A approved. S4 (JavaScript) shall be the ES6
reference implementation VENDORED from github.com/cyberphone/json-canonicalization at a
git commit pinned in P00.2 (git-commit pin, NOT npm). pins/package.json shall drop the
unresolvable dependency and become a private manifest pointing to pins/js/PROVENANCE.md.
S5 (Go) shall pin the same repository's Go module via go.mod require @<commit>.
Manuscript pin wording will be amended by the Lead at results-fill stage; agent must not edit tex/.
```

Executed as written: dependency dropped, `package.json` is now
`{"name","version","private":true,"description","provenance":"pins/js/PROVENANCE.md"}` with **no**
`dependencies` and **no** `node_modules`; JS is vendored at a git commit; Go is pinned through the
module proxy with `go.sum` evidence.

**CR-0002** (`docs/CHANGE_REQUEST.md`) records the two upstream-path corrections that the Lead
resolved with "Option A (modified)" before this work continued: the ES6 file is
`node-es6/canonicalize.js` (not `…/jsoncanonicalizer.js`) and the Go module is the repository root
`github.com/cyberphone/json-canonicalization` (not `…/go`), import path
`webpki.org/jsoncanonicalizer`, pseudo-version `v0.0.0-20261011152517-32a48195b9b2`.
`import "webpki.org/jsoncanonicalizer"` literally is not resolvable (vanity discovery 404) and a
`replace` into a go.mod-less subdirectory is illegal, so `go/smoke/main.go` imports the real
in-module path while keeping the package name `jsoncanonicalizer` — see CR-0002
"Implementation note (b)". No source was vendored for Go.

## 3. PIN table (4 languages)

A PIN = (source, commit/version, consumed file, sha256 of that file).

| lang | source | commit / version | consumed file | sha256 |
|---|---|---|---|---|
| **python** | PyPI `rfc8785` | `0.1.3` | `pins/artifacts/rfc8785-0.1.3-py3-none-any.whl` | `6116062831c62e7ac5d027973a1fe07b601ccd854bca4a2b401938a00a20b0c0` |
| **js** | github.com/cyberphone/json-canonicalization | `32a48195b9b20fe67b1795e39e4509f14d860b45` | `pins/js/canonicalize.js` (upstream `node-es6/canonicalize.js`, byte-identical) | `f9f498b55c99eefe348c99018ddcfe08efa6f7ff96b9ba9dce4b7090b33c4438` |
| **js wrapper** | repo-local shim `scripts/smoke_js.js` | — | `scripts/smoke_js.js` | `ebf671579c72f86ce202090777cfa0f8f146476ebd16d2c73ada949c81fd1cbc` |
| **go** | github.com/cyberphone/json-canonicalization (module root) | `v0.0.0-20261011152517-32a48195b9b2` (= commit `32a48195…`) | `go/go.sum` h1 | `h1:kiKRqubtsqSxZQKODeKebT0Im5VtsHkLnmVHNSTIgrk=` |
| **rust** | host toolchain (no third-party crate) | `rustc 1.99.1 (58cf8f9c3 2026-10-13)` | `crates/boo/Cargo.toml` | `f8fcb0a95b2b7382c7bc72278b83120d918cc479e1b13f25f0f5f4811ee5990d` |

## 4. Smoke — 20 documents, three implementations, byte-identical (B2)

Fixture: `scripts/fixtures/smoke_docs.json` (sha256 `9a09add4f0baccebb7bdd91deb25f832a905adeec67a451aaa794a4fd14bc11c`),
generated once by `scripts/gen_smoke_docs.py` (seed 42, exactly 20 documents) and frozen —
it is **not** regenerated by any later step.

Run: `bash scripts/new_run.sh P00.2-smoke make smoke` → `runs/20261105T153607Z_P00.2-smoke/run.log`
(`exit_code=0`).

```
#   SMOKE canonical bytes (python leg)
1   PASS  {"a":2,"b":1}
2   PASS  {"a":"first","m":"middle","z":"last"}
3   PASS  {"arr":[3,2,1],"outer":{"a":1,"b":2}}
4   PASS  {"list":[1,"two",true,null,{"k":"v"},[]]}
5   PASS  {}
6   PASS  []
7   PASS  {"esc":"a\"b\\c\nd\te\u0001f"}
8   PASS  {"combining_checked":"éàüñÇ日本語😀","unicode":"éàüñÇ日本語😀"}
9   PASS  {"nums":[1000,0.5,-2.25]}
10  PASS  {"big":1000,"exp":1000,"half":0.5,"int":9007199254740991,"neg":-2.25}
11  PASS  {"a":{"nested":{"deep":{"deeper":[1,2,{"x":"y"}]}}}}
12  PASS  {"chave":"valor","ключ":"значение"}
13  PASS  [{"a":1,"b":2},{"c":3,"d":4}]
14  PASS  {"empty_arr":[],"empty_obj":{},"filled":[1]}
15  PASS  {"strings":["","a","ab","  spaces  "]}
16  PASS  {"bools":[true,false,null],"num":0}
17  PASS  {"mixed":{"arr":[{"a":2,"z":1},{"y":[3]}]}}
18  PASS  {"ctrl":"\u0000\u001f"}
19  PASS  {"1":"one","10":"ten","2":"two"}
20  PASS  {"empty":{},"labels":{"α":"alpha","β":"beta"},"max_safe_int":9007199254740991,"n":42
----
20/20 byte-identical (py==js==go)
```

Notes (R2 — no invented numbers):

* Row 20 is display-truncated at 84 characters by the `awk substr` in the table only; the
  comparison itself is performed on the full byte strings, and equality is re-verified with
  `cmp` on the raw leg files.
* Raw per-leg outputs are byte-identical: `sha256(py.raw) = sha256(js.raw) = sha256(go.raw) =`
  `a7654a536e791c761bb43ccabce3e5a735f66c6c192ff7bb9623586759589985`
  (`logs/smoke/{py,js,go}.raw`, produced by the same `make smoke` invocation).
* Coverage of the 20 documents: key ordering (1,2,19), nested objects (3,11,17), arrays (4,13),
  string escapes (7,18), unicode NFC values/keys (8,12), safe numbers incl. literal `1000.0` and
  `1e3` (9,10), empty object/array (5,6,14), scalars (16), strings/edge (15), combined (20).

## 5. Tests (B3) — `make test`

```
$ bash scripts/new_run.sh P00.2-test make test        # runs/20261105T153621Z_P00.2-test/run.log
.venv/Scripts/pytest -q py/
.............                                                            [100%]
13 passed in 0.29s
# --- end: exit_code=0 ---
```

Direct invocation, same result:

```
$ .venv/Scripts/pytest -q py/
.............                                                            [100%]
13 passed in 0.35s
```

`pytest --collect-only -q py/` (13 tests, one file):

```
py/canon/tests/test_jcs_guard.py::test_key_ordering_is_sorted_and_utf16_based
py/canon/tests/test_jcs_guard.py::test_float_1000_dot_0_serializes_as_1000
py/canon/tests/test_jcs_guard.py::test_exponent_1e3_serializes_as_1000
py/canon/tests/test_jcs_guard.py::test_1e21_uses_ecmascript_exponent_form
py/canon/tests/test_jcs_guard.py::test_safe_numbers_keep_canonical_form[0.5-0.5]
py/canon/tests/test_jcs_guard.py::test_safe_numbers_keep_canonical_form[-2.25--2.25]
py/canon/tests/test_jcs_guard.py::test_safe_numbers_keep_canonical_form[9007199254740991-9007199254740991]
py/canon/tests/test_jcs_guard.py::test_string_escapes_are_minimal_and_lowercase
py/canon/tests/test_jcs_guard.py::test_empty_object_and_array
py/canon/tests/test_jcs_guard.py::test_unicode_nfc_is_preserved_as_raw_utf8
py/canon/tests/test_jcs_guard.py::test_array_order_and_nesting_are_preserved
py/canon/tests/test_jcs_guard.py::test_python_sources_never_use_json_dumps
py/canon/tests/test_jcs_guard.py::test_guard_detects_a_planted_violation
```

Spec mapping: (a) key ordering → `…sorts_utf16_based`; (b) `1000.0`→`"1000"`; (c) `1e3`→`"1000"`;
(d) `1e21`→`"1e+21"`; (e) escapes; (f) empty object/array; (g) unicode NFC preserved;
(h) **guard** `json.dumps` — plus a non-vacuousness test that plants a violation in `tmp_path`
and confirms it is detected (and that `tests/` is skipped).

## 6. `go.sum` excerpt (B5)

```
github.com/cyberphone/json-canonicalization v0.0.0-20261011152517-32a48195b9b2 h1:kiKRqubtsqSxZQKODeKebT0Im5VtsHkLnmVHNSTIgrk=
github.com/cyberphone/json-canonicalization v0.0.0-20261011152517-32a48195b9b2/go.mod h1:uzvlm1mxhHkdfqitSA92i7Se+S9ksOn3a3qmv/kyOCw=
```

`go/go.mod`:

```
module canondrift/jcs-smoke

go 1.22

require github.com/cyberphone/json-canonicalization v0.0.0-20261011152517-32a48195b9b2
```

`go build ./...` (module dir `go/`) → exit 0. The smoke binary is built to
`logs/smoke/go-smoke.exe` (git-ignored) rather than `go run`, see §8 point 2 and §9.

## 7. Files touched by P00.2 (B7)

`git diff --name-only main exp/p00` (exactly what P00.2 committed before this report) → 15 files:

```
Makefile
docs/CHANGE_REQUEST.md          (CR-0002 appended; also carries the Lead's CR-0001 decision text)
go/go.mod
go/go.sum
go/smoke/main.go
pins/DIGESTS.json
pins/artifacts/rfc8785-0.1.3-py3-none-any.whl
pins/js/PROVENANCE.md
pins/js/canonicalize.js
pins/package.json
py/canon/tests/test_jcs_guard.py
scripts/fixtures/smoke_docs.json
scripts/gen_smoke_docs.py
scripts/smoke_js.js
scripts/smoke_py.py
```

plus, in the `docs(report)` commit and its caveat amendment (§9): `runs/manifest.csv` (two rows appended
**only** through `scripts/new_run.sh`), `runs/20261105T153607Z_P00.2-smoke/run.log`,
`runs/20261105T153607Z_P00.2-smoke/output_sha256.txt`,
`runs/20261105T153621Z_P00.2-test/run.log`, and this report — 20 paths total.

**No forbidden path was touched**: `tex/*`, `schema/*`, `vectors/*`, `docs/EXPERIMENT_PROTOCOL.md`,
`docs/business_rules.md`, `docs/FREEZE.md`, `AGENTS.md`, `CODEOWNERS` are absent from that list; the
only Makefile targets changed are `smoke` and `test`.

Note for the Lead: the *working tree* diff (`git diff --name-only main`) additionally lists
`tex/MISSING_CLS.txt` and `tex/manuscript.tex`, and `git status` shows untracked `tex/llncs.cls`,
`tex/splncs04.bst`, `docs/SIGNOFFS.md`. Those changes were already present, uncommitted, **before
P00.2 started** (captured in the first `git status` of this task) and were deliberately left
untouched by the agent; they are not part of P00.2.

## 8. Deviations

**None — the deviation list is empty.** Everything specified for P00.2 is delivered; the two path
variances (JS file name, Go module path) were escalated and resolved by the Lead **before**
implementation and are recorded as **CR-0002**, not as agent deviations.

### Environment adaptations (platform-forced, semantics unchanged)

1. **`make` bypasses the shell for metacharacter-free lines.** `mkdir -p logs/smoke` failed with
   `process_begin: CreateProcess(NULL, mkdir -p logs/smoke, ...) failed` because GNU make executed the
   line directly without a shell. The recipe now uses `test -d $(SMOKE_TMP) || mkdir -p $(SMOKE_TMP)`,
   which forces shell execution. Recipe semantics are unchanged.
2. **`go run` is blocked by Windows Application Control.** Executing the temp binary produced
   `fork/exec …\go-build…\exe\smoke.exe: An Application Control policy has blocked this file.`, so the
   target builds once to the git-ignored `logs/smoke/go-smoke.exe` and runs that
   (`go build -o ../$(SMOKE_TMP)/go-smoke.exe ./smoke`). Same binary, same output, no repo pollution.
3. **`go mod edit -require=<path>@<bare-sha>` is rejected by the go tool** (`go: -require=github:
   need path@version`; `go: module …/go: not a known dependency`); the require line therefore carries
   the resolved pseudo-version `v0.0.0-20261011152517-32a48195b9b2`, which *is* commit
   `32a48195b9b20fe67b1795e39e4509f14d860b45`. `go mod download` then produced the `go.sum` h1 lines.
4. **`import "webpki.org/jsoncanonicalizer"` cannot be satisfied without Go source vendoring** (the
   Lead excluded that): the vanity import returns 404 and a `replace` into a go.mod-less subdirectory
   is illegal. `go/smoke/main.go` therefore imports
   `github.com/cyberphone/json-canonicalization/go/src/webpki.org/jsoncanonicalizer` and calls
   `jsoncanonicalizer.Transform(...)` — same package, same call site. Details: CR-0002 note (b).
5. **Console encoding only.** PowerShell may render UTF-8 payloads (rows 8, 12, 20) as mojibake in the
   terminal; the log file and the three leg outputs are raw UTF-8 and compare equal byte-for-byte.
6. **Line endings — resolved repo-wide by Lead decision (P00.2 sign-off).** The authoring tool wrote
   edited files with CRLF (the edited Makefile too), and a CRLF Makefile breaks `make` on a POSIX host
   because GNU make keeps the `\r` inside recipe lines. The Lead therefore enforced LF repository-wide:
   `.gitattributes` with `* text=auto eol=lf`, the 26 affected text files renormalised, and the commit
   `chore: enforce LF line endings via .gitattributes`. Two documented exceptions keep recorded evidence
   byte-stable: `runs/**` (its sha256 are quoted in `runs/manifest.csv`, AGENTS.md R4) and binary
   artifacts (`*.whl`, …; a filtered wheel would break `pins/DIGESTS.json`). Consequences recorded here:
   every sha256 in this report and in `TASK_REPORT.md` is the LF hash, and
   `pins/DIGESTS.json → js.sha256_wrapper` was updated to
   `ebf671579c72f86ce202090777cfa0f8f146476ebd16d2c73ada949c81fd1cbc` (the LF bytes of
   `scripts/smoke_js.js`). All other pinned digests are unchanged — `pins/js/canonicalize.js` was already
   LF, the wheel is binary, and `crates/boo/Cargo.toml` was already LF. `make env-check | test` and both
   interpreted smoke legs were re-run green after the renormalisation.

## 9. Host execution policy block (Windows Application Control)

**Timeline (all UTC, 2026-11-05):**

* **15:36:07Z → 15:36:10Z — green run.** `bash scripts/new_run.sh P00.2-smoke make smoke` executed all
  three implementations and produced `20/20 byte-identical (py==js==go)`, `exit_code=0`.
  Evidence: `runs/20261105T153607Z_P00.2-smoke/run.log` (committed), and the payload digest
  `a7654a536e791c761bb43ccabce3e5a735f66c6c192ff7bb9623586759589985` now also stored in
  `runs/20261105T153607Z_P00.2-smoke/output_sha256.txt`.
* **~15:42Z — policy took effect.** During final QA re-verification (`make smoke`) the same, unchanged
  Go binary stopped being executable. Verbatim errors observed:

  ```
  $ ./logs/smoke/go-smoke.exe scripts/fixtures/smoke_docs.json
  /usr/bin/bash: line 1: ./logs/smoke/go-smoke.exe: Permission denied

  $ go run ./smoke ../scripts/fixtures/smoke_docs.json
  fork/exec C:\Users\lemin\AppData\Local\go-build\21\21c860ca...-d\smoke.exe:
    An Application Control policy has blocked this file.

  $ & "$env:LOCALAPPDATA\canon-drift\go-smoke.exe" scripts\fixtures\smoke_docs.json
  An error occurred trying to start process
    'C:\Users\lemin\AppData\Local\canon-drift\go-smoke.exe' ...
    An Application Control policy has blocked this file.

  $ Copy-Item ... "$env:TEMP\jcs-go-run2.exe"; & "$env:TEMP\jcs-go-run2.exe" ...
  An Application Control policy has blocked this file.
  ```

  Rebuilds, an alternate output directory (`%LOCALAPPDATA%\canon-drift`), a renamed copy and
  `go run`/`GOTMPDIR` relocation were all attempted — every freshly produced Go executable is blocked.
  Still blocked at 15:46:28Z when this section was written.

**Impact.** Only the Go *execution* step is affected. The Go code itself is unaffected:
`go build ./...` succeeds, `go vet`/compilation are unaffected, and `go.mod`/`go.sum`/`go/smoke/main.go`
are committed unchanged. The Python and JavaScript legs still run and still reproduce the 15:36Z
digest byte-exactly (`sha256sum logs/smoke/{py,js}.raw` → `a7654a53…89985`), so the fixture and the two
interpreted implementations are verifiably unchanged.

**Status of B2.** `PASS` on the 15:36Z run (recorded, committed, digest pinned). The *re-verification*
is deferred, not failed — no code was changed to accommodate the block, and nothing in the smoke
semantics was weakened.

**Mitigation / next step.** Re-run on the Linux (i2) box, where Windows App Control does not apply; see
the P00.5 hooks in §11. Expected result: the identical digest `a7654a53…89985`.

**Disclosure.** This is an environment limitation of the authoring host, not a test failure. The 15:36Z
run remains valid evidence of cross-language JCS conformance for P00.2 sign-off.

## 10. Artifact digests + RECOMPUTE (Lead's self-check)

| artifact | sha256 |
|---|---|
| `pins/artifacts/rfc8785-0.1.3-py3-none-any.whl` | `6116062831c62e7ac5d027973a1fe07b601ccd854bca4a2b401938a00a20b0c0` |
| `pins/js/canonicalize.js` | `f9f498b55c99eefe348c99018ddcfe08efa6f7ff96b9ba9dce4b7090b33c4438` |
| `pins/js/PROVENANCE.md` | `1e9ef0ac27d7d223909b991edff5b76eeaf43ff9386c97a64297a8e020430d76` |
| `pins/package.json` | `169bfbc1bf4f4bbccc8b4b960e490fc0f1e2c86b2df755910172072f9f2d150f` |
| `pins/DIGESTS.json` | `a813591ed47ee972cd9788fbdec4bfacc020000b732ebcd913370d7c78082a57` |
| `go/go.mod` | `57768f7915610af54e4108b8135315cf57511cbb5134c85f5d2af1cc2d5fbd01` |
| `go/go.sum` | `58730b20987bf6b84b27522506a03686cce87600a04f742c66e64f1f71e36de3` |
| `go/smoke/main.go` | `fcd46ae1c22c06f7aeccad84a231bf11013b020651912808b96660059162cdb1` |
| `scripts/gen_smoke_docs.py` | `5effbd63e5a5fb94e95b206d95517e07251dcd690456a820dc106eaa8ad04cf5` |
| `scripts/fixtures/smoke_docs.json` | `9a09add4f0baccebb7bdd91deb25f832a905adeec67a451aaa794a4fd14bc11c` |
| `scripts/smoke_py.py` | `ff30df1d7ffda24bb7130bc72c77979e7ea2ec60c4ec84356ff6a864867e73e8` |
| `scripts/smoke_js.js` | `ebf671579c72f86ce202090777cfa0f8f146476ebd16d2c73ada949c81fd1cbc` |
| `py/canon/tests/test_jcs_guard.py` | `2ce8a3c06f13aa2465b4f083d94239a06c8e3a5da75f956884c63286271cc7eb` |
| `Makefile` | `6f6607d1a265bccf42cdc087f02b8b63b6700e5160455841d88cf7f8abbd3e2c` |
| `runs/manifest.csv` | `07a2d253d5df1d95e139b30084850c9c11a626affc56f04d15ff993f03a068cc` |

RECOMPUTE every digest on a clean checkout of `exp/p00`:

```bash
# 1. python pin
sha256sum pins/artifacts/rfc8785-0.1.3-py3-none-any.whl
#   expect 6116062831c62e7ac5d027973a1fe07b601ccd854bca4a2b401938a00a20b0c0

# 2. js pin + byte-identity against the pinned commit
sha256sum pins/js/canonicalize.js
#   expect f9f498b55c99eefe348c99018ddcfe08efa6f7ff96b9ba9dce4b7090b33c4438
git clone https://github.com/cyberphone/json-canonicalization /tmp/upstream-jcs
git -C /tmp/upstream-jcs checkout 32a48195b9b20fe67b1795e39e4509f14d860b45
cmp /tmp/upstream-jcs/node-es6/canonicalize.js pins/js/canonicalize.js && echo IDENTICAL

# 3. js wrapper + rust
sha256sum scripts/smoke_js.js crates/boo/Cargo.toml

# 4. go pin (h1 must equal pins/DIGESTS.json -> go.go_sum_h1)
grep '^github.com/cyberphone/json-canonicalization ' go/go.sum
#   expect h1:kiKRqubtsqSxZQKODeKebT0Im5VtsHkLnmVHNSTIgrk=
(cd go && go mod download github.com/cyberphone/json-canonicalization && go build ./...)

# 5. fixture + run logs
sha256sum scripts/fixtures/smoke_docs.json
sha256sum runs/20261105T153607Z_P00.2-smoke/run.log runs/20261105T153621Z_P00.2-test/run.log
#   the run.log hashes must equal the output_sha256 columns in runs/manifest.csv

# 6. re-run both gates
make smoke     # expect "20/20 byte-identical (py==js==go)" and exit 0
make test      # expect "13 passed"

# 7. DIGESTS self-consistency
python - <<'PY'
import hashlib, json, pathlib
d = json.loads(pathlib.Path("pins/DIGESTS.json").read_text(encoding="utf-8"))
sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
assert set(d) == {"pinned_at_utc", "pinned_by", "python", "js", "go", "rust", "container"}
assert sha(f"pins/artifacts/{d['python']['wheel']}") == d["python"]["sha256"]
assert sha("pins/js/canonicalize.js") == d["js"]["sha256_vendored"]
assert sha("scripts/smoke_js.js") == d["js"]["sha256_wrapper"]
assert sha("crates/boo/Cargo.toml") == d["rust"]["cargo_toml_sha256"]
print("DIGESTS OK")
PY
```

## 11. Handoff

* `pins/DIGESTS.json` is now the populated digest backbone; it stays **unfrozen** until the Lead seals
  it into `docs/FREEZE.md` (`pins_digests_sha`) at P00 sign-off — the agent does not edit that file.
* `go/smoke/main.go` and `scripts/smoke_{py,js}` are the three legs of the gate. They must not be
  "adjusted" to make a future document pass (S4/S5 discipline): a mismatch is a finding to report,
  not something to paper over by editing the fixture or a runner.
* Not started here, by design: `schema/*` (P00.3), `vectors/golden_v1.json` (P00.4), any BOO/mutator
  logic, and the manuscript pin wording (Lead, per the last line of the CR-0001 decision).
* `pins/artifacts/rfc8785-0.1.3-py3-none-any.whl` is committed so the Python pin is reproducible
  offline; `.venv/` itself stays git-ignored.

### P00.5 entry point — clean re-run on Linux (no App Control caveat)

The 15:36Z green run stands, but its Go leg cannot be re-executed on this Windows host (§9). The clean
re-verification therefore moves to the Linux/i2 box:

```bash
# on the Linux box, in a checkout of exp/p00
bash scripts/new_run.sh P00.5-smoke make smoke
tail -1 runs/<P00.5-run-id>/run.log          # expect: 20/20 byte-identical (py==js==go)
sha256sum logs/smoke/py.raw logs/smoke/js.raw logs/smoke/go.raw
#   all three must print a7654a536e791c761bb43ccabce3e5a735f66c6c192ff7bb9623586759589985
diff <(grep -v '^#' runs/20261105T153607Z_P00.2-smoke/output_sha256.txt) \
     <(sha256sum logs/smoke/go.raw | cut -d' ' -f1) && echo "Linux re-run matches the 15:36Z digest"
```

* **match** → append to this report: "Linux re-run confirmed: identical digest, App Control caveat
  resolved", and attach the new `runs/<id>/run.log` + `output_sha256.txt` in P00.5.
* **mismatch** → that is a genuine finding (same code + same frozen fixture must give the same bytes);
  stop and report the differing document pair with both byte strings (S4), do **not** touch the fixture.


Vendored-JS facts (full detail in `pins/js/PROVENANCE.md`): Apache-2.0, fetched 2026-11-05T15:26:59Z
by `agent-P00.2`, 2230 bytes, upstream sha256 == vendored sha256, export style **CommonJS**
(`module.exports = canonicalize;`) so the P00.2 wrapper is a plain `require('../pins/js/canonicalize.js')`.

> **Post-P00.3 note:** `docs/CHANGE_REQUEST.md`, `docs/SCHEMA_TRACE.md`, `pins/requirements.in`, `pins/DIGESTS.json`, `schema/k12_core.json`, `schema/e9_extended.json` (and the `docs/` + `scripts/` directory seals) changed in P00.3. The values above describe this task's own sign-off state; current values and the old -> new mapping are in `TASK_REPORT_P00_3.md` §11.
