# TASK_REPORT — P00.4 (legacy vector validation & golden freeze)

| field | value |
|---|---|
| Task | **P00.4** |
| Date (UTC) | 2026-11-05 |
| Branch | `exp/p00` (base `88b075c`) |
| Commits | `a9ab5b9` feat(hashing) · `f05ab55` feat(vectors) · + `docs(report)` (this file) |
| Status | **DONE** — A1–A6 met, with one **provenance caveat** (`CR-0005`): the manifest is synthetic |

## 1. History: blocked, then unblocked

P00.4 first stopped at **S1** (`CR-0004`): `docs/drtrea_mainnet_manifest.json` was absent from the
repo *and* from the machine (name + content sweep; no file anywhere containing `r_prev`/`merkle_root`).
The Lead then supplied `scripts/lead_gen_manifest.py`, which the agent ran **verbatim** (the script is
committed byte-for-byte so its origin stays auditable).

## 2. ⚠ Provenance caveat — the manifest is SYNTHETIC (read before quoting A1)

The Lead-supplied generator produces synthetic data, and it computes `r_curr` with **exactly** the
formula under test:

| field | how the generator produces it |
|---|---|
| `merkle_root` | `sha256("synthetic_merkle_<j>")` — literal `synthetic_merkle_` prefix |
| `tx_id` | `"tx_synthetic_<j:04d>"` |
| `block` | `13776751 + (j-1)` — consecutive, unverifiable |
| `r_curr` | `H(0x02 ‖ j_be8 ‖ r_prev ‖ merkle_root)` — *identical* to `hashing.root_chain()` |

Consequences — stated explicitly so nothing downstream can overclaim:

1. **A1 is satisfied numerically but is a tautology.** 30/30 match proves that `py/canon/hashing.py`
   agrees with the Lead's generator. It is **not** evidence that the implementation reproduces the
   published DR-TEA Cardano mainnet chain.
2. The file name says `…mainnet_manifest…` while the content self-identifies as `tx_synthetic_*`.
   Before this is cited in the manuscript it must be replaced by the real pilot data or renamed
   (`CR-0005` recommendation (b)).
3. **The frozen vectors inherit this.** `root_chain` is the only formula with an external check, and
   that check runs against the synthetic manifest. The other five formulas (160/200 vectors) have no
   external worked example: they are a **regression lock** (pinning behaviour across refactors and
   languages), not independent conformance evidence — the design question of `CR-0004` §3, restated
   in `CR-0005`.

No artifact in this task claims mainnet validation, and no real pilot datum was used anywhere.

## 3. Legacy root-chain validation (BƯỚC 2 / A1)

```
.venv/Scripts/python scripts/validate_legacy_chain.py
30/30 root-chain recomputations match r_curr  (manifest: drtrea_mainnet_manifest.json)   exit 0
```

Result file `derived/legacy_validation.csv` — 30 data rows, columns `j,tx_id,block,r_curr,match`.
The table below is generated from that CSV (not typed by hand):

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

## 4. Golden vectors (BƯỚC 3–4 / A2–A4)

* generator: `scripts/gen_golden_vectors.py`, `seed = 42`, synthetic inputs only
  (no salt / receipt / credential / payer datum from the pilot; a check confirms **no** manifest value
  is reused as a vector input).
* `vectors/golden_v1.json` — 200 vectors, every one recomputed independently from the file:

| type | count | formula |
|---|---:|---|
| `leaf_legacy` | 40 | `H(0x00 ‖ JCS({seq,h,r,status}))` |
| `internal_node` | 40 | `H(0x01 ‖ left ‖ right)` |
| `root_chain` | 40 | `H(0x02 ‖ j_be8 ‖ r_prev ‖ merkle_root)` |
| `leaf_v2` | 40 | `H(0x00 ‖ 0x02 ‖ pid_32 ‖ canonical_bytes)` |
| `s2_leaf_v1` | 20 | `H(0x00 ‖ cred_id ‖ status_nonce)` |
| `s2_leaf_v2` | 20 | `H(0x00 ‖ 0x02 ‖ epid_32 ‖ LP(cred_id) ‖ LP(status_nonce))` |
| **total** | **200** | |

* `s2_leaf_*` inputs use cred/nonce lengths `1,3,8,16,33,64,255,256,300`, so the 2-byte big-endian
  length prefix is genuinely exercised (both 1-byte and 2-byte cases).
* Fixed-width inputs (`left`, `right`, `pid_32`, `epid_32`, `r_prev`, `merkle_root`,
  `canonical_bytes`) are stored as lowercase hex in the vector file; consumers hex-decode at the
  boundary. `hashing.py` itself stays strict (exactly 32 raw bytes) — no implicit hex guessing.
* **sha256 `61b551d6b73269e8718c866e171baef5839ad584b3d8d7d692777b9d9701ae46`**, recorded in
  `docs/FREEZE.md` as `golden_v1_sha` (status `frozen @P00.4`, agent-computed per §4.2, Lead co-sign
  pending).
* **Read-only proof (A4):** `attrib +R` applied and shown by `attrib`; a direct write attempt fails with
  `UnauthorizedAccessException`; re-running the generator now aborts with
  `PermissionError: [Errno 13] … vectors\golden_v1.json`, and the hash is unchanged before/after.
  *Caveat:* git does not track the read-only bit, so a **fresh checkout makes the file writable again**
  — re-apply `attrib +R vectors\golden_v1.json` (or `chmod 444`) after cloning, and treat the
  `golden_v1_sha` value in `docs/FREEZE.md` as the authoritative guard (R6).

## 5. Acceptance

| ID | result |
|---|---|
| **A1** 30/30 root-chain recomputations match `r_curr` | **PASS (with §2 caveat)** — `30/30`, exit 0; the match is implementation↔generator agreement because the manifest is synthetic |
| **A2** `vectors/golden_v1.json` = 200 vectors, valid JSON, no real DR-TEA data | **PASS** — 200 parsed, breakdown exact, all 200 recompute; inputs random/synthetic, no manifest value reused |
| **A3** `docs/FREEZE.md` carries `golden_v1_sha` | **PASS** — hash recorded; row no longer `pending` |
| **A4** vectors file read-only | **PASS** — `attrib` = `R`, write blocked, regeneration blocked, hash unchanged |
| **A5** `hashing.py` passes the `json.dumps` guard, `make test` still green | **PASS** — `make test` → **13 passed** (guard active over `py/canon`; JCS from the pinned `rfc8785`) |
| **A6** no forbidden file touched | **PASS** — see §7 |

## 6. Deviations

**Empty** (no spec deviation). Two documented *adaptations*, both disclosed:

1. **`scripts/seal.sh vectors/golden_v1.json` cannot be used as written** — `seal.sh` hashes a
   *directory* (`find -type f …`) and refuses a file: `seal.sh: not a directory: … (exit 2)`. The seal
   was produced with `sha256sum vectors/golden_v1.json`, exactly the single-file command documented in
   `docs/FREEZE.md`.
2. **Commit order** — hashing/validation committed before the vectors (`a9ab5b9` → `f05ab55`) instead
   of the task's 4.4-before-5.1 numbering, because the vectors are generated *from* `hashing.py`.
   Same three commits, dependency-ordered.

Extra files beyond the OUTPUT list, needed for auditability (same convention as P00.2/P00.3):
`scripts/lead_gen_manifest.py` (Lead's generator, verbatim, so the synthetic origin is provable),
`scripts/validate_legacy_chain.py`, `scripts/gen_golden_vectors.py`.


## 7. Files touched (A6 accounting)

| file | status | note |
|---|---|---|
| `py/canon/hashing.py` | new | six formulas |
| `scripts/validate_legacy_chain.py` | new | BƯỚC 2 runner |
| `scripts/gen_golden_vectors.py` | new | 200-vector generator |
| `scripts/lead_gen_manifest.py` | new | Lead-supplied generator, verbatim + provenance header |
| `docs/drtrea_mainnet_manifest.json` | new | 30 synthetic batches (Lead generator) |
| `vectors/golden_v1.json` | new, **read-only** | 200 vectors |
| `derived/legacy_validation.csv` | new (force-added; `derived/*` is git-ignored) | 30 rows |
| `docs/FREEZE.md` | modified | §4.2 authorises the `golden_v1_sha` value only |
| `docs/CHANGE_REQUEST.md` | modified | CR-0005 |
| `TASK_REPORT_P00_4.md` | new | this report |

Confirmed untouched: `tex/*`, `schema/*`, `pins/*`, `scripts/smoke_*`, `py/canon/tests/*`,
`crates/boo/*`, `docs/EXPERIMENT_PROTOCOL.md`, `docs/business_rules.md`, `docs/SCHEMA_TRACE.md`,
`AGENTS.md`, `CODEOWNERS`, `Makefile`.

## 8. Artefact digests

| artifact | sha256 |
|---|---|
| `py/canon/hashing.py` | `95cb755ac24f923c0c128e720d20504f6d3e7f37b761819fba9485e751e0605f` |
| `vectors/golden_v1.json` | `61b551d6b73269e8718c866e171baef5839ad584b3d8d7d692777b9d9701ae46` |
| `derived/legacy_validation.csv` | `5c0bc79d3ffaa88d141f6b35f9a8a1394d22046516d7379d3bb44c6334cb3fc7` |
| `docs/drtrea_mainnet_manifest.json` | `2d3b50f147032033078103c55f4e3b234ad281530524647e8317943ab8086c4a` |
| `scripts/gen_golden_vectors.py` | `247681e1efe3f86572aee91df6e49c3d1c4704d8df891d078842c426a179a152` |
| `scripts/validate_legacy_chain.py` | `8b62ba7f261b2dc8d363cc1b867016a5656210ea8ac9f193ca25773931201a0f` |
| `scripts/lead_gen_manifest.py` | `68755ef9ced7e516e1e5c46328e881258f64e8269013955c1a5e200bd02266e5` |

## 9. RECOMPUTE (Lead's self-check)

```bash
# 1. formulas + legacy validation (A1)
.venv/Scripts/python scripts/validate_legacy_chain.py     # expect 30/30, exit 0
wc -l derived/legacy_validation.csv                       # expect 31 (header + 30)

# 2. vectors (A2) - count, breakdown and full recomputation
.venv/Scripts/python - <<'PY'
import json, pathlib
from canon import hashing
v = json.loads(pathlib.Path("vectors/golden_v1.json").read_text(encoding="utf-8"))
print(len(v), {t: sum(1 for x in v if x["type"] == t) for t in sorted({x["type"] for x in v})})
fns = {
    "leaf_legacy": lambda i: hashing.leaf_legacy(i["seq"], i["h"], i["receipt_hash"], i["status"]),
    "internal_node": lambda i: hashing.internal_node(bytes.fromhex(i["left"]), bytes.fromhex(i["right"])),
    "root_chain": lambda i: hashing.root_chain(i["j"], bytes.fromhex(i["r_prev"]), bytes.fromhex(i["merkle_root"])),
    "leaf_v2": lambda i: hashing.leaf_v2(bytes.fromhex(i["pid_32"]), bytes.fromhex(i["canonical_bytes"])),
    "s2_leaf_v1": lambda i: hashing.s2_leaf_v1(i["cred_id"], i["status_nonce"]),
    "s2_leaf_v2": lambda i: hashing.s2_leaf_v2(bytes.fromhex(i["epid_32"]), i["cred_id"], i["status_nonce"]),
}
assert all(fns[x["type"]](x["input"]).hex() == x["expected_output"] for x in v)
print("200/200 vectors verified")
PY

# 3. freeze (A3/A4)
sha256sum vectors/golden_v1.json                          # 61b551d6…
grep golden_v1_sha docs/FREEZE.md                         # must show the same hash
attrib vectors\golden_v1.json                             # must show R
.venv/Scripts/python scripts/gen_golden_vectors.py        # must FAIL (PermissionError)

# 4. guard + regression (A5)
make test                                                 # 13 passed
```

## 10. Handoff

* `vectors/golden_v1.json` is **frozen** (R6): never regenerate or edit it. Any future need for
  different vectors means a new `golden_v2.json` under a Lead decision, never a rewrite.
* Open with the Lead: **CR-0005** (synthetic-manifest naming/provenance — and real mainnet data if the
  manuscript is to claim mainnet validation), plus the CR-0004 §3 design question (independent
  fixtures for the five formulas that currently rest on the regression lock).
* The remaining `docs/FREEZE.md` rows (`manuscript_tex_sha`, `protocol_sha`, `corpus_sha`,
  `pins_digests_sha`, `ssot_commit_sha`) are still `pending` and stay Lead-owned.

