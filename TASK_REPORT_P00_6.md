# TASK_REPORT — P00.6 (real DR-TEA mainnet manifest validation)

| field | value |
|---|---|
| Task | **P00.6** (CR-0005 closure attempt against the real artifact) |
| Date (UTC) | 2026-11-05 |
| Branch | `exp/p00` (base `b7bad91`, tag `p00-close`) |
| Verdict | **CR-0006 OPEN — CR-0005 stays OPEN; P01.3 gate stays blocked** |
| Rule honoured | `py/canon/hashing.py` **not modified** (S2); vectors untouched |

## 1. Provenance (BƯỚC 1)

| item | value |
|---|---|
| Repo | `https://github.com/leminhtuan/DR-TEA` |
| Commit | `f8c796fb30a92e395bfe14cbbbbffc6f120523f8` (shallow clone, depth=1) |
| Manifest in artifact | `results/e7_mainnet_live_manifest.json` (26,822 B) |
| Copied to | `docs/drtea_mainnet_manifest_REAL.json` — **byte-identical**, sha256 `f5dbc2fe037db808885d35648c4e2dd84df32e684c3e98b9056a41da181e9e3b` |
| Sidecar | `docs/drtea_mainnet_manifest_REAL.provenance.json` (sha256 `32b30f50b53b505b48447e59ea4431adf5cd49feaa5b245e267510e2eb37f283`) |
| Retrieved (UTC) | 2026-11-05T22:44:21Z |
| Search trail | `data/mainnet_pilot/manifest.json` ✗, `data/mainnet_pilot/` ✗, `artifacts/mainnet/` ✗, `pilot/` ✗ → content search over all 32 text files found `results/e7_mainnet_live_manifest.json` (only file carrying `prev_root`/`merkle`) |

Structural checks (BƯỚC 2.3):

```
batch count                 : 30  (batch_id 0..29, 0-based)
genesis prev_root_hex[0]    : 0^64                                  OK
prev_root_hex[i] == root[i-1]: True (all i)                          OK (chained)
n_events per batch          : 1681 each, total 50,430                OK (matches paper)
block span (companion CSV)  : 13,776,751 → 13,776,801                OK (matches paper)
tx ids                      : 30 distinct, e.g. 16578034c2a4fae0…  → e1c93118914f6094…
```

## 2. Result of the campaign formula (BƯỚC 2)

```
bash scripts/new_run.sh P00.6-real-manifest ./.venv/Scripts/python.exe \
     scripts/validate_legacy_chain.py --manifest docs/drtea_mainnet_manifest_REAL.json \
     --csv derived/legacy_validation_real.csv --columns extended --live-csv <artifact>/results/e7_mainnet_live.csv

manifest : drtea_mainnet_manifest_REAL.json (30 batches)
  adapter j           <- batch_id
  adapter r_prev      <- prev_root_hex
  adapter merkle_root <- <none>            <-- the manifest publishes no MerkleRoot(B_j)
  adapter r_curr      <- root_hex
  adapter tx_id       <- <none>            <-- joined from the companion CSV
  adapter block       <- <none>            <-- joined from the companion CSV
0/30 root-chain recomputations match                                   exit 1
```

`derived/legacy_validation_real.csv` — 30 rows, columns
`j,tx_id,block,r_curr_expected,r_curr_computed,match,error_if_any`; every row carries the reason
("missing per-batch events Merkle root …"). `runs/20261105T224718Z_P00.6-real-manifest/run.log`
records the run (`exit_code=1`).

## 3. Diagnosis — the artifact uses a different chaining rule (BƯỚC 3.2)

To rule out "the manifest is unreliable", the pilot's pipeline was reproduced from its own seed
(`scripts/e7_preflight.py`: `random.Random(42)`, 30 × 1681 events, one `randint(0,1680)` per batch)
and the **artifact's** Eq. 6 was applied:

```
python scripts/drtea_eq6_repro.py --manifest docs/drtea_mainnet_manifest_REAL.json \
       --live-csv <artifact>/results/e7_mainnet_live.csv --csv derived/legacy_validation_real_eq6.csv

batches                     : 30
artifact Eq. 6 reproduced   : 30/30        <-- the manifest is authentic and reproducible
campaign Eq. (0x02 frame)   : 0/30
first campaign divergence  : j=0
  manifest r_j    = 6860e20e18c2ca15c0c4c8e15c50fe6655f45e05a98449108bb2386dd80b1b48
  campaign would  = 243b7c29a7ad371aa040374b0603f37bdbf5432420e21169aa61feadd8f14a32
```

| | construction |
|---|---|
| artifact (`specs/formal-model.md` Eq. 6, `services/ingestion/merkle.py`) | `r_j = MerkleRoot([r_{j-1}] + B_j)` — predecessor root is leaf index 0 |
| campaign (`tex/manuscript.tex` `eq:rootchain`, `py/canon/hashing.py`) | `r_j = H(0x02 ‖ j:uint64_be ‖ r_{j-1} ‖ MerkleRoot(B_j))` |

Leaf (`0x00`) and internal (`0x01`) hashing agree; **the chaining differs**, so no published root can
be reproduced by the campaign formula. Full analysis: **`docs/CR-0006-OPEN.md`**.

## 4. Per-batch evidence (spliced from `derived/legacy_validation_real_eq6.csv`)

Hashes are truncated for readability (`…`); the CSV carries the full 64-hex values.

| j | tx_id (start) | block | published r_j (start) | Eq.6 (artifact) | campaign (§6) |
|---:|---|---:|---|---|---|
| 0 | `16578034c2a4fae0…` | 13776751 | `6860e20e18c2ca15c0c4…` | MATCH | differ |
| 1 | `7cc8c7556658bb6a…` | 13776757 | `d631f744e4cc63aa9848…` | MATCH | differ |
| 2 | `ff6a27762f10718d…` | 13776758 | `50ca5df63bba9169f2d7…` | MATCH | differ |
| 3 | `2b3be31a7505145e…` | 13776759 | `1fe708cc3da7640b3108…` | MATCH | differ |
| 4 | `2f687e20d6225427…` | 13776760 | `c5b29224ca070cf22cd0…` | MATCH | differ |
| 5 | `7bf6c69040a37810…` | 13776761 | `7e9ae52de299a43d8e95…` | MATCH | differ |
| 6 | `35d39ea05acc87e4…` | 13776762 | `14e09ce2c7d91412e76c…` | MATCH | differ |
| 7 | `d1ba6e75bc6102dc…` | 13776763 | `f9208962833865fcb6eb…` | MATCH | differ |
| 8 | `d7d0369395501bcd…` | 13776765 | `9e820c93bbdd1aecf8e9…` | MATCH | differ |
| 9 | `37ecd969bfa376bd…` | 13776766 | `03307bbec0c02dc12fd0…` | MATCH | differ |
| 10 | `ebc5e1b922e7f510…` | 13776768 | `aae632cb6b895297425d…` | MATCH | differ |
| 11 | `bdaba9094c445d84…` | 13776769 | `3539b51fdb0243e31f82…` | MATCH | differ |
| 12 | `e2e8836ab21f463c…` | 13776770 | `48596f2b25d28c7a757f…` | MATCH | differ |
| 13 | `01938a5ff90c1192…` | 13776773 | `b3a4c92c1aaea51f6871…` | MATCH | differ |
| 14 | `ffeb69d519b0a33f…` | 13776775 | `1cc777aba20ac33a9c68…` | MATCH | differ |
| 15 | `d8e6f66fd2a24044…` | 13776776 | `a8b587684fdfd030ed59…` | MATCH | differ |
| 16 | `6a96542d7a13c886…` | 13776778 | `6c76ef9bb87fa19fa8bb…` | MATCH | differ |
| 17 | `2258905ea3266d51…` | 13776779 | `4e688a88fbfa149d4aa4…` | MATCH | differ |
| 18 | `e6dc22e14abc578c…` | 13776781 | `4283fc0f4bb02c194459…` | MATCH | differ |
| 19 | `50de050a3dedd8af…` | 13776782 | `ae9c9155d32fda08595f…` | MATCH | differ |
| 20 | `47a38b1992d976cc…` | 13776783 | `6517b67acf2083badea8…` | MATCH | differ |
| 21 | `86b6487c614482b4…` | 13776784 | `9b93f1acdff38eeff4f3…` | MATCH | differ |
| 22 | `bbd95bb5acaa2347…` | 13776786 | `9a354918964d8f752a1e…` | MATCH | differ |
| 23 | `2e0525c2270cbb4e…` | 13776787 | `4753d15a856871028f4c…` | MATCH | differ |
| 24 | `ebcfdc95b041fdca…` | 13776790 | `458b36a775ec39ab990b…` | MATCH | differ |
| 25 | `914b6547f111262b…` | 13776792 | `a5143ef590fba0c9bae0…` | MATCH | differ |
| 26 | `04112b95e7cb8e22…` | 13776796 | `5a953746fae3f53ad461…` | MATCH | differ |
| 27 | `b280892eebb4d4a4…` | 13776798 | `7376621b05a01e791694…` | MATCH | differ |
| 28 | `6389c536096ee4d1…` | 13776799 | `cc7a54d013c1fee2a5cb…` | MATCH | differ |
| 29 | `e1c93118914f6094…` | 13776801 | `93885fb6ccb19fcf24ba…` | MATCH | differ |

## 5. Acceptance

| ID | result |
|---|---|
| **C1** REAL manifest + provenance exist, commit SHA recorded, block span matches the paper | **PASS** — `docs/drtea_mainnet_manifest_REAL.json` (byte-identical) + `.provenance.json`; `f8c796fb…`; span 13,776,751–13,776,801 |
| **C2** either closure **or** CR-0006 + hashing.py untouched + CR-0005 open | **PASS (the CR-0006 branch)** — `docs/CR-0006-OPEN.md` committed, `hashing.py` untouched, CR-0005 stays OPEN |
| **C3** `vectors/golden_v1.json` still read-only, sha256 unchanged | **PASS** — `0785c6cc…0b876f`, `attrib` = `R` |
| **C4** `py/canon/hashing.py` never modified | **PASS** — `git diff` vs `p00-close` shows no change |
| **C5** synthetic manifest preserved as regression fixture | **PASS** — `docs/drtrea_mainnet_manifest.json` unchanged; validator still reports **30/30** on it and the P00.4 CSV is byte-identical (`5c0bc79d…`) |
| **C6** `runs/manifest.csv` gained a row for `validate_legacy_chain.py` | **PASS** — `20261105T224718Z_P00.6-real-manifest` (+ the audit row `…224734Z_P00.6-eq6-audit`) |

## 6. Artefact digests

| artifact | sha256 |
|---|---|
| `docs/drtea_mainnet_manifest_REAL.json` | `f5dbc2fe037db808885d35648c4e2dd84df32e684c3e98b9056a41da181e9e3b` |
| `docs/drtea_mainnet_manifest_REAL.provenance.json` | `ee15bc9b2b22b7141e4cf61361a3336497681cfeb97c4cedefc87820b7b03fea` |
| `derived/legacy_validation_real.csv` | `cc989ba9dc27ee945cb731cfb0439d92ae65dd732c15964bf893e71dbd23646f` |
| `derived/legacy_validation_real_eq6.csv` | `4332844b4746c63966dc4814daa1fc681c3ffd85586cb3dc16b66443443ba10b` |
| `scripts/validate_legacy_chain.py` | `29c4babc756c7538d40a004984bd063b8325de708bdf3564c51a7109c2e184b7` |
| `scripts/drtea_eq6_repro.py` | `8e3f346ccb09c96237333e5ded7594cf9ff77c334c7fc58877b7b1e953783f38` |
| `runs/20261105T224718Z_P00.6-real-manifest/run.log` | `928896291e208260897bd5fdcdd137b5a62a1acc1fd8c9699dc697d059fdd895` |
| `runs/20261105T224734Z_P00.6-eq6-audit/run.log` | `7f7b9575c388ffe2ad9fbdef528ddf00e507d39207d14e9e569251a9b10a4d20` |

## 7. How this compares with the synthetic fixture (P00.4)

| | synthetic (`docs/drtrea_mainnet_manifest.json`) | real (`docs/drtea_mainnet_manifest_REAL.json`) |
|---|---|---|
| origin | Lead's `scripts/lead_gen_manifest.py` | artifact @ `f8c796fb…` |
| `r_curr` produced by | **the same formula under test** | the DR-TEA pipeline (`MerkleRoot([prev]+B_j)`) |
| campaign formula | **30/30 match** (tautological, CR-0005) | **0/30 match** (CR-0006) |
| value | regression lock: guards the formula against refactors | exposes the specification↔implementation divergence |

Both fixtures are kept: the synthetic one still pins the campaign implementation, the real one
documents that the implementation does not match the deployed pipeline.

## 8. RECOMPUTE (Lead's own check)

```bash
# 1. provenance
git clone --depth=1 https://github.com/leminhtuan/DR-TEA /tmp/drtea-artifact
git -C /tmp/drtea-artifact rev-parse HEAD                       # f8c796fb30a92e395bfe14cbbbbffc6f120523f8
sha256sum /tmp/drtea-artifact/results/e7_mainnet_live_manifest.json
#   → f5dbc2fe037db808885d35648c4e2dd84df32e684c3e98b9056a41da181e9e3b
cmp /tmp/drtea-artifact/results/e7_mainnet_live_manifest.json docs/drtea_mainnet_manifest_REAL.json \
  && echo IDENTICAL

# 2. campaign formula → expect 0/30, exit 1
.venv/Scripts/python scripts/validate_legacy_chain.py \
  --manifest docs/drtea_mainnet_manifest_REAL.json --csv /tmp/v.csv --columns extended \
  --live-csv /tmp/drtea-artifact/results/e7_mainnet_live.csv

# 3. artifact Eq. 6 reproduction → expect 30/30 vs 0/30
.venv/Scripts/python scripts/drtea_eq6_repro.py --manifest docs/drtea_mainnet_manifest_REAL.json \
  --live-csv /tmp/drtea-artifact/results/e7_mainnet_live.csv --csv /tmp/eq6.csv

# 4. invariants
git diff p00-close -- py/canon/hashing.py | wc -l                # expect 0
sha256sum vectors/golden_v1.json                                 # 0785c6cc…
.venv/Scripts/python scripts/validate_legacy_chain.py --csv /tmp/synth.csv   # synthetic: 30/30, exit 0
make test                                                        # 13 passed
```

## 9. Handoff

* **Gate status**: P00.6 ≠ CLOSED → **P01.3 remains blocked**, as the Lead's own gate line states.
* **Decision needed** (`docs/CR-0006-OPEN.md` §7): re-freeze the formula on the artifact's
  construction (new manuscript equation + new `golden_v2.json`), or keep the manuscript formula and
  treat the divergence as the campaign's finding, or obtain the missing `MerkleRoot(B_j)` values.
* Nothing in `vectors/`, `pins/`, `schema/`, `tex/`, `docs/FREEZE.md` or `py/canon/hashing.py` was
  touched by this task.


## 10. Lead Decision (2026-11-07)

> Transcribed verbatim from the Lead's 2026-11-07 decision message ("QUYẾT ĐỊNH LEAD: CR-0006 —
> DIVERGENCE LÀ FINDING, KHÔNG PHẢI BUG"). The decision text is the Lead's; the agent only appended
> it here and made no change to any frozen artefact.

**Status**: P00.6 closed as "divergence finding"

**Rationale**:

- The divergence between manuscript formula (Eq. `\ref{eq:rootchain}`) and artifact formula
  (Eq. 6 in `specs/formal-model.md`) is a real spec↔implementation gap
- This exemplifies Property P3 violations: two implementations of the same spec produce different
  roots
- The artifact's formula is simpler but lacks explicit batch indexing
- Our manuscript formula provides stronger domain separation and batch indexing
- Re-running with artifact's formula reproduced 30/30 roots, confirming manifest authenticity and
  ruling out data corruption
- Agent correctly followed R8 (stop, don't modify `hashing.py` to force match)

**Decision**:

- Retain manuscript formula for remainder of campaign
- Report divergence as CR-0006 (open) and document as case study
- Unblock P01.3 (P00.6 closed as finding)
- CR-0005 remains open (synthetic manifest still valid for regression testing)

**Scientific value**:

This finding demonstrates that even published, peer-reviewed systems can suffer from silent
canonicalization drift when chaining semantics are underspecified. The divergence is not a bug in
either implementation; it is a spec gap that survived conformance testing and mainnet deployment.

**Consequences for the campaign (agent's reading, for confirmation)**:

| Item | Before | After |
|---|---|---|
| `py/canon/hashing.py` | manuscript formula, frozen | **unchanged** — manuscript formula retained (R8 respected, no v2) |
| `vectors/golden_v1.json` | frozen `0785c6cc…` | **unchanged** — no `golden_v2.json` is created |
| `docs/CR-0006-OPEN.md` | OPEN | **unchanged** (already correct) — CR-0006 stays OPEN as the documented divergence |
| `docs/FREEZE.md` | frozen rows | **unchanged** |
| P00.6 gate | OPEN → P01.3 blocked | **CLOSED as finding** → P00.6 no longer blocks P01.3 |
| Manuscript | Eq. `\ref{eq:rootchain}` | retained; the divergence becomes a new subsection at **P05.2** (Lead's text supplied verbatim in the 2026-11-07 message; `tex/*` remains Lead-owned and untouched by the agent) |

