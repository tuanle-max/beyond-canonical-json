# TASK_REPORT — P00.4 (legacy vector validation & golden freeze)

| field | value |
|---|---|
| Task | **P00.4** (continued from S1; executed per **CR-0004 Option 3**) |
| Date (UTC) | 2026-11-05 |
| Branch | `exp/p00` |
| Status | **DONE** — A1–A6 met. 170/200 vectors are anchored on **OS-tool** digests, 30/200 on manifest ground truth |
| Provenance flags | **CR-0005** (manifest is synthetic) · interim `61b551d6…` vector build superseded by `0785c6cc…` before Lead co-sign |

## 1. What CR-0004 changed

The first pass (commits `a9ab5b9`/`f05ab55`/`9e651a3`) produced all 200 `expected_output` values with
`hashlib` inside `canon.hashing`, i.e. the vectors validated the implementation against itself. CR-0004
(Option 3) requires an **OS-level** anchor for the non-`root_chain` vectors. This pass therefore:

1. exposes a `*_pre_image` builder for each formula in `py/canon/hashing.py`, so the OS tool hashes
   exactly the bytes the formula hashes (single source of truth, no duplicated formula logic);
2. regenerates `vectors/golden_v1.json` with **170 OS-anchored** and **30 manifest-anchored** digests;
3. freezes the new file (hash `0785c6cc…`) and supersedes the interim build (`61b551d6…`) in
   `docs/FREEZE.md` — the interim build was never Lead-co-signed, so this is a pre-sign-off
   correction, not a re-freeze of an accepted artefact (R6 respected).

## 2. ⚠ Provenance caveat still standing (CR-0005)

The manifest was produced by the Lead-supplied `scripts/lead_gen_manifest.py` and is **synthetic**
(`merkle_root = sha256("synthetic_merkle_<j>")`, `tx_id = "tx_synthetic_<j>"`), and its `r_curr` was
computed with the very formula under test. Therefore the 30/30 match below is
implementation↔generator agreement, **not** evidence of agreement with the DR-TEA Cardano mainnet
chain. The OS anchoring fixes the *other* 170 vectors (they no longer depend on Python `hashlib`),
but it cannot make a synthetic manifest authoritative. See CR-0005 for the remedies
(real pilot batches, rename to `…_synthetic.json`, or keep + relabel).

## 3. Legacy root-chain validation (BƯỚC 2 / A1)

```
.venv/Scripts/python scripts/validate_legacy_chain.py
30/30 root-chain recomputations match r_curr  (manifest: drtrea_mainnet_manifest.json)   exit 0
```

`derived/legacy_validation.csv` — 30 data rows, columns `j,tx_id,block,r_curr,match`. The table below
is generated from that CSV (never typed by hand):

| j | tx_id | block | r_curr (hex) | match |
|---:|---|---:|---|---|
| 1 | `tx_synthetic_0001` | 13776751 | `50151a549495a1084ce24945d72947c20982f487785fb955bd1256ac896ca955` | TRUE |
| 2 | `tx_synthetic_0002` | 13776752 | `3b28132e240050d364b05ee7c577add5d2e77f4f9251673772fd2ca5239b630f` | TRUE |
| 3 | `tx_synthetic_0003` | 13776753 | `5987df7d4275338345a3da5cdce3bc6d9c5d7cbf284966dfea0e15486236ee6c` | TRUE |
| 4 | `tx_synthetic_0004` | 13776754 | `fcda356117e44309212b17cc4f63f7854c61a5db44a30369f67a2e3cf76114cd` | TRUE |
| 5 | `tx_synthetic_0005` | 13776755 | `8688bb94be53fd7c2a8f8f0cad162c322ea3f9d41f17a7ae82c1bd5b0f3190a6` | TRUE |
| 6 | `tx_synthetic_0006` | 13776756 | `7093859f6828cd113ecf6e3bb9f463c7224afb154431ed5baab646b54e5cb8e1` | TRUE |
| 7 | `tx_synthetic_0007` | 13776757 | `9ff4069235de857851a4b23bd48cbf6d6d753a876859b3afdd60ad88e3711df9` | TRUE |
| 8 | `tx_synthetic_0008` | 13776758 | `27755565b7cd327d2e87f029edc53a874aa539d771d3bf9e1e71bad2e2da39e5` | TRUE |
| 9 | `tx_synthetic_0009` | 13776759 | `f6705d2cd1948e9202fb77341a1c8ea1b560e52adfb40bdb3d3d9ff53cce1cc0` | TRUE |
| 10 | `tx_synthetic_0010` | 13776760 | `ed9cb78565ec301994d8b9106adb10f3d979407b923831c32cdd63198a3b3317` | TRUE |
| 11 | `tx_synthetic_0011` | 13776761 | `4efcbf8869c4638d560de8e6b84d46f8b68dbbe9888c777a2e4909ac1d470f94` | TRUE |
| 12 | `tx_synthetic_0012` | 13776762 | `9d99f58b0344d8b4bf30e8319101049ac2d8c03ef38f909da0e011045fe07d17` | TRUE |
| 13 | `tx_synthetic_0013` | 13776763 | `508679927984b28509d1962ccf90c928a3fb798ab3f750fce327a83f18b8a555` | TRUE |
| 14 | `tx_synthetic_0014` | 13776764 | `73d7241a74f0f81851fc72841ca4187094b39586729657089eab8dc94b591f8b` | TRUE |
| 15 | `tx_synthetic_0015` | 13776765 | `104e1772d190e67f15b87b43fea8072f72d1ad68fcd3d0e21554ccf8c9d60005` | TRUE |
| 16 | `tx_synthetic_0016` | 13776766 | `4d16720268d75a9e66991d5213ef79c7164cbad0d9feac605086db3044cf2722` | TRUE |
| 17 | `tx_synthetic_0017` | 13776767 | `49db98a46e5a6274b5b06cdb75de8cdf20ab7ff537813b26899d94186f4e710d` | TRUE |
| 18 | `tx_synthetic_0018` | 13776768 | `d919658f8d0cac3a12ce81ba39a46710e35cf87c447849b6fd6f76054d26f10a` | TRUE |
| 19 | `tx_synthetic_0019` | 13776769 | `af08e3caeb0f85a700a7cb1ffa7056753d9b56bc8b4f49a5c3d4250786b05f35` | TRUE |
| 20 | `tx_synthetic_0020` | 13776770 | `a0602d613042705063bf0bceacd4a7fe2393ceb29edcf2b0fd61ecfb2510db21` | TRUE |
| 21 | `tx_synthetic_0021` | 13776771 | `988be2b284374a0d81678e2461db1cf478fffd3d2f8ad5cf569de414dca5f944` | TRUE |
| 22 | `tx_synthetic_0022` | 13776772 | `b857616b645ab0085dd940c54ac6d62b6b8aae0d3d9ecb899eda32ad7dcfaf04` | TRUE |
| 23 | `tx_synthetic_0023` | 13776773 | `ab1ab87a40416a5ffddef3ae0714a05f5e379819fca1aeba7903b8a3d367932d` | TRUE |
| 24 | `tx_synthetic_0024` | 13776774 | `bdb02ecbefe540ba8437144f73c521d712b7bb8bb0e5f66eca28cb911e95c874` | TRUE |
| 25 | `tx_synthetic_0025` | 13776775 | `61eff44e364fa69cb327fd82f80e60a81d8b4d0ff9cd26987c5ad096bfc2e106` | TRUE |
| 26 | `tx_synthetic_0026` | 13776776 | `2da4a7ec38314f9eee9ff50511719402e381ddc96865dd6ee2d162132357bfd0` | TRUE |
| 27 | `tx_synthetic_0027` | 13776777 | `2254e73f546628db3c7e49c1af2eb37c6b696049843c300d444d9153d1145e8e` | TRUE |
| 28 | `tx_synthetic_0028` | 13776778 | `7e28cbd66789019b5259e4ed6ab7d305216ec21249aa08da5bbdb1a439ff2d3e` | TRUE |
| 29 | `tx_synthetic_0029` | 13776779 | `839f94549f0dbc6c44df772aa891d1e37769329cff7fd0393f4dfbd822fad9e1` | TRUE |
| 30 | `tx_synthetic_0030` | 13776780 | `4362dd4e6d6f64c4b564e91c13f302d487e24531ce67cbe4d8f2a17d2eea5f9a` | TRUE |

## 4. Golden vectors (BƯỚC 3–4 / A2, A3, A4) — OS-anchored

`scripts/gen_golden_vectors.py`, `seed = 42`, synthetic inputs only, deterministic (re-running
reproduces the same bytes).

| type | count | `expected_output` anchor |
|---|---:|---|
| `root_chain` | 30 | **manifest ground truth** (`r_curr` of batches j=1..30) |
| `root_chain` | 10 | **OS tool** (chain continued past the manifest, j=31..40) |
| `leaf_legacy` | 40 | **OS tool** |
| `internal_node` | 40 | **OS tool** |
| `leaf_v2` | 40 | **OS tool** |
| `s2_leaf_v1` | 20 | **OS tool** |
| `s2_leaf_v2` | 20 | **OS tool** |
| **total** | **200** | 170 OS-anchored + 30 manifest-anchored |

### A3 evidence — how the expected outputs were produced

The exact OS command used for the 170 anchored vectors (single batched invocation, recorded verbatim
in `derived/os_hash_evidence.log`):

```
pwsh -NoProfile -NonInteractive -Command "Get-ChildItem -LiteralPath '<tmpdir>' -Filter *.bin |
  Get-FileHash -Algorithm SHA256 |
  ForEach-Object { $_.Hash.ToLower() + CHR(9) + $_.Path }"
```

* Pre-images are written to `%TEMP%\canon-drift-p00.4-preimages-<rand>\NNN_<type>.bin` (raw bytes,
  binary mode) and hashed by **`Get-FileHash -Algorithm SHA256`** — a PowerShell tool, not Python.
  The generator falls back from `pwsh` to `powershell` if needed.
* Python then recomputes each digest with `canon.hashing` and **aborts with S3 on any mismatch**; all
  200 passed, and were re-verified independently afterwards (0 mismatches).
* **Second-tool cross-check:** one vector was re-hashed with `certutil -hashfile <file> SHA256` and
  matched the `Get-FileHash` value exactly (recorded in the evidence log header) — two independent OS
  tools agree with each other and with the implementation.
* Audit trail: `derived/os_hash_evidence.log` — 7 header lines + **170 data rows**
  (`label · pre_image_bytes · os_sha256`), sha256 `4fb1eb15a9587f6fd28dac2f427c08314949994b91bec9567a600173fd2f6519`.
  Sample rows (copied from the log, not typed):

```
031_root_chain	73	94092952dbfecb6050f24d7abf99506423ae6832b6c0688f99f9542d40467160
041_leaf_legacy	180	22a5e5b42a429253eebea125e902c7de18be941d32286f101637999f11847e6e
071_leaf_legacy	177	510ba23ea72a4613c9e4b48b677ed88ce7d2ebf92edf7b80456134c96d374cd7
```

* No pre-image is derived from real pilot data; the 10 chained `root_chain` vectors start from the
  manifest head but use freshly generated `merkle_root` values (verified: no manifest `merkle_root`
  is reused as an input).
* **freeze** (`sha256sum vectors/golden_v1.json`, the single-file command documented in
  `docs/FREEZE.md`): `0785c6cc0ea35eaa63aca595493a76aad8de9565c91783c3d042490f9d0b876f`, recorded as
  `golden_v1_sha`.
* **read-only proof (A4):** `attrib +R` applied (`attrib` shows `R`); a write attempt raises
  `UnauthorizedAccessException`; re-running the generator aborts with
  `PermissionError: [Errno 13] … vectors\golden_v1.json`; hash unchanged before/after. *Caveat:* git
  does not track the read-only bit — re-apply `attrib +R` after a fresh clone, and treat the
  `golden_v1_sha` value as the authoritative guard (R6).


## 5. Acceptance

| ID | result |
|---|---|
| **A1** 30/30 root-chain recomputations match `r_curr` | **PASS (with §2 caveat)** — `30/30`, exit 0; the manifest is synthetic so this is implementation↔generator agreement |
| **A2** `vectors/golden_v1.json` = 200 vectors, valid JSON | **PASS** — 200 parsed; 40/40/40/40/20/20 |
| **A3** the 160 non-`root_chain` vectors carry OS-tool `expected_output` (not Python `hashlib`) | **PASS** — 160 (+10 chained `root_chain`) anchored by `Get-FileHash -Algorithm SHA256`, cross-checked with `certutil`; evidence log with 170 rows; S3 assertion inside the generator, all passed |
| **A4** `docs/FREEZE.md` updated; file read-only | **PASS** — `golden_v1_sha` = `0785c6cc…`; `attrib` = `R`; write and regeneration blocked; hash unchanged |
| **A5** `hashing.py` passes the `json.dumps` guard | **PASS** — `make test` → 13 passed (JCS via pinned `rfc8785`; guard scans `py/canon`) |
| **A6** no forbidden file touched | **PASS** — see §7 |

## 6. Deviations

**Empty.** Four documented *adaptations*:

1. **`scripts/seal.sh vectors/golden_v1.json` cannot run as written** — `seal.sh` hashes a directory
   and refuses a file (`seal.sh: not a directory`, exit 2). Used `sha256sum`, the single-file command
   documented in `docs/FREEZE.md` (§4.1's intent preserved).
2. **One batched OS invocation instead of 170 separate ones** — pre-images are staged and hashed by a
   single `Get-ChildItem … | Get-FileHash` call (≈6 s instead of ≈85 s). Same tool, same result; the
   exact command is recorded in the evidence log.
3. **`pwsh` preferred over `powershell`** — the Windows PowerShell 5.1 child could not resolve
   `Get-FileHash` in this environment, so the generator tries `pwsh` first and falls back to
   `powershell`. Same cmdlet either way; `certutil` was used as a second-tool cross-check.
4. **`hashing.py` gained six `*_pre_image` builders** (extension of §1.1's API). They exist so the OS
   tool hashes exactly the bytes the formulas hash instead of duplicating formula logic in the
   generator. The six public formulas behave exactly as before — verified: the *interim* vector build
   still recomputed 200/200 against the refactored module.

Supersession note (R6): the interim vector build (`61b551d6…`, commit `f05ab55`) was replaced by
`0785c6cc…` **before** Lead co-sign, because CR-0004 changed the required anchoring method. The old
bytes remain retrievable from git history; `docs/FREEZE.md` carries only the current value.

## 7. Files touched (A6 accounting)

| file | status | note |
|---|---|---|
| `py/canon/hashing.py` | modified | six formulas + six `*_pre_image` builders |
| `vectors/golden_v1.json` | regenerated, **read-only** | 200 vectors, `0785c6cc…` |
| `derived/os_hash_evidence.log` | new | 170 OS-anchor rows + command + cross-check |
| `derived/legacy_validation.csv` | unchanged | 30 rows, `5c0bc79d…` |
| `scripts/gen_golden_vectors.py` | rewritten | OS-anchored generation |
| `scripts/validate_legacy_chain.py` | unchanged | BƯỚC 2 runner |
| `scripts/lead_gen_manifest.py` | unchanged | Lead's generator, verbatim |
| `docs/drtrea_mainnet_manifest.json` | unchanged | 30 synthetic batches |
| `docs/FREEZE.md` | modified | `golden_v1_sha` only (§4.2 authority) |
| `TASK_REPORT_P00_4.md` | rewritten | this report |

Untouched: `tex/*`, `schema/*`, `pins/*`, `scripts/smoke_*`, `py/canon/tests/*`, `crates/boo/*`,
`docs/EXPERIMENT_PROTOCOL.md`, `docs/business_rules.md`, `docs/SCHEMA_TRACE.md`, `AGENTS.md`,
`CODEOWNERS`, `Makefile`.


## 8. Artefact digests

| artifact | sha256 |
|---|---|
| `py/canon/hashing.py` | `8d495ed00f61a8adcefed41f27caecfb55ead29ea70928792f85a7f6f8902095` |
| `vectors/golden_v1.json` | `0785c6cc0ea35eaa63aca595493a76aad8de9565c91783c3d042490f9d0b876f` |
| `derived/os_hash_evidence.log` | `4fb1eb15a9587f6fd28dac2f427c08314949994b91bec9567a600173fd2f6519` |
| `derived/legacy_validation.csv` | `5c0bc79d3ffaa88d141f6b35f9a8a1394d22046516d7379d3bb44c6334cb3fc7` |
| `scripts/gen_golden_vectors.py` | `f8e57a76bdbd81191920635d48980e0ff16ceca19d4ecea5c6692c9ebdc108b3` |
| `docs/drtrea_mainnet_manifest.json` | `2d3b50f147032033078103c55f4e3b234ad281530524647e8317943ab8086c4a` |

## 9. RECOMPUTE (Lead's self-check)

```bash
# 1. formulas + legacy validation (A1)
.venv/Scripts/python scripts/validate_legacy_chain.py    # 30/30, exit 0
wc -l derived/legacy_validation.csv                      # 31

# 2. vectors (A2): count, breakdown, anchor accounting, full recomputation
.venv/Scripts/python - <<'PY'
import json, pathlib
from canon import hashing
v = json.loads(pathlib.Path("vectors/golden_v1.json").read_text(encoding="utf-8"))
print(len(v), {t: sum(1 for x in v if x["type"] == t) for t in sorted({x["type"] for x in v})})
print("sources:", {s: sum(1 for x in v if x["source"] == s) for s in {x["source"] for x in v}})
fns = {
 "leaf_legacy": lambda i: hashing.leaf_legacy(i["seq"], i["h"], i["receipt_hash"], i["status"]),
 "internal_node": lambda i: hashing.internal_node(bytes.fromhex(i["left"]), bytes.fromhex(i["right"])),
 "root_chain": lambda i: hashing.root_chain(i["j"], bytes.fromhex(i["r_prev"]), bytes.fromhex(i["merkle_root"])),
 "leaf_v2": lambda i: hashing.leaf_v2(bytes.fromhex(i["pid_32"]), bytes.fromhex(i["canonical_bytes"])),
 "s2_leaf_v1": lambda i: hashing.s2_leaf_v1(i["cred_id"], i["status_nonce"]),
 "s2_leaf_v2": lambda i: hashing.s2_leaf_v2(bytes.fromhex(i["epid_32"]), i["cred_id"], i["status_nonce"]),
}
assert all(fns[x["type"]](x["input"]).hex() == x["expected_output"] for x in v)
print("200/200 recompute OK")
PY

# 3. A3 audit trail: command + cross-check in the header, 170 data rows
head -8 derived/os_hash_evidence.log
grep -vc '^#' derived/os_hash_evidence.log          # expect 170

# 4. A4 freeze
sha256sum vectors/golden_v1.json                    # 0785c6cc…
grep golden_v1_sha docs/FREEZE.md                   # same hash
attrib vectors\golden_v1.json                       # shows R
.venv/Scripts/python scripts/gen_golden_vectors.py  # must FAIL (PermissionError)

# 5. A5 guard
make test                                           # 13 passed
```

## 10. Handoff

* Vectors are frozen at `0785c6cc…` (R6). Any future change means a new `golden_v2.json` under a Lead
  decision — never a rewrite of this file.
* **CR-0005 remains open**: the manifest is synthetic, so A1 is implementation↔generator agreement.
  If the manuscript will claim mainnet validation, real pilot batches are required; re-running
  `scripts/validate_legacy_chain.py` then suffices and the frozen vectors stay untouched (a mismatch
  would be S2 with the pair reported, formula unchanged).
* Lead co-sign still needed for the `golden_v1_sha` value in `docs/FREEZE.md`; the other five rows
  remain `pending` and Lead-owned.

