# CR-0006 — Real manifest vs. implemented formula mismatch

**Status: OPEN** (P00.6, 2026-11-05)
**Blocks:** P00.6 closure of CR-0005 → the P01.3 gate stays **blocked**.
**Rule honoured:** `py/canon/hashing.py` was **not** modified (P00.4 S2 / P00.6 S2).

## 1. What was validated

| item | value |
|---|---|
| Artifact | `https://github.com/leminhtuan/DR-TEA` @ `f8c796fb30a92e395bfe14cbbbbffc6f120523f8` |
| Manifest path | `results/e7_mainnet_live_manifest.json` |
| Provenance | `docs/drtea_mainnet_manifest_REAL.provenance.json` |
| Local copy (byte-identical) | `docs/drtea_mainnet_manifest_REAL.json`, sha256 `f5dbc2fe037db808885d35648c4e2dd84df32e684c3e98b9056a41da181e9e3b` |
| Batches | **30** (`batch_id` 0..29), 1,681 events each = **50,430** events |
| Block span | **13,776,751 → 13,776,801** (companion `results/e7_mainnet_live.csv`) — matches the paper's reference span |
| Chain continuity of published roots | `prev_root_hex[i] == root_hex[i-1]` for all i: **OK**; genesis `prev_root_hex[0] = 0^64` |
| Tx ids | 30 distinct (`16578034…` … `e1c93118…`), from the companion CSV |

## 2. Evidence

| file | content |
|---|---|
| `derived/legacy_validation_real.csv` | 30 rows, **0/30 match** — every row carries the machine-readable reason |
| `derived/legacy_validation_real_eq6.csv` | 30 rows: artifact Eq. 6 reproduced **30/30**, campaign formula **0/30** |
| `runs/20261105T224718Z_P00.6-real-manifest/run.log` | campaign validator run (`exit_code=1`) |
| `runs/20261105T224734Z_P00.6-eq6-audit/run.log` | Eq. 6 reproduction run (`exit_code=0`) |

## 3. Diagnosis: two different chaining constructions

**Artifact — `specs/formal-model.md` (Eq. 6) and `services/ingestion/merkle.py`:**

```
leaves_j = [r_{j-1}] + B_j          # predecessor root is leaf index 0
r_j      = MerkleRoot(leaves_j)     # leaf H(0x00||d), node H(0x01||L||R), odd leaf duplicated
```

**Campaign — `tex/manuscript.tex` `eq:rootchain` and `py/canon/hashing.py::root_chain`:**

```
r_j = H(0x02 || j:uint64_be || r_{j-1} || MerkleRoot(B_j))
```

The leaf (0x00) and internal (0x01) hashing agree between the two; **the chaining differs**: the
artifact folds the predecessor root into the batch's Merkle tree as an extra leaf, whereas the
campaign computes a domain-separated 0x02 frame over `(j, r_{j-1}, MerkleRoot(B_j))`.

Because these are structurally different, the campaign formula cannot reproduce a single published
root — and the reverse also holds: the artifact's construction cannot be recovered from the campaign's
inputs, even with a correct `MerkleRoot(B_j)`.

## 4. Reproduction that rules out "artifact is bogus"

The pilot's event stream is deterministic (`scripts/e7_preflight.py`: `random.Random(42)`,
30 × 1,681 events, one `randint(0, 1680)` draw per batch). Re-deriving those hashes and applying the
artifact's own Eq. 6 reproduces **all 30 published roots**:

```
$ python scripts/drtea_eq6_repro.py --manifest docs/drtea_mainnet_manifest_REAL.json \
      --live-csv <artifact>/results/e7_mainnet_live.csv --csv derived/legacy_validation_real_eq6.csv
batches                     : 30
artifact Eq. 6 reproduced   : 30/30
campaign Eq. (0x02 frame)   : 0/30
first campaign divergence  : j=0
  manifest r_j    = 6860e20e18c2ca15c0c4c8e15c50fe6655f45e05a98449108bb2386dd80b1b48
  campaign would  = 243b7c29a7ad371aa040374b0603f37bdbf5432420e21169aa61feadd8f14a32
```

So the manifest is **authentic and internally reproducible**; the mismatch is a **formula-level
divergence**, not a data problem.

## 5. Secondary findings (also relevant to a clean 30/30)

1. **The manifest publishes no per-batch `MerkleRoot(B_j)`.** Only the chained root `root_hex` and the
   predecessor link are stored, so `H(0x02||j||r_{j-1}||MerkleRoot(B_j))` cannot be evaluated from the
   published file alone; the reproduction above had to regenerate `B_j` from the seed.
2. **No `tx_id` / `block` in the manifest** — they exist only in `results/e7_mainnet_live.csv`
   (joined by `batch_id`; the adapter records this).
3. **Index base**: artifact `batch_id` is **0-based** (0..29); the campaign's `j` has been used
   1-based in the synthetic fixture. The run used `--j-offset 0` (ids as published); a 1-based
   convention would need `--j-offset 1`. Neither choice can rescue the mismatch, it only shifts it.

## 6. Hypotheses (for the Lead to adjudicate)

| # | hypothesis | status after P00.6 |
|---|---|---|
| (a) | **manuscript Eq. 2/3/4 differ from the DR-TEA implementation** | **CONFIRMED** — structurally different chaining; artifact reproducible 30/30 under its own rule, campaign 0/30 |
| (b) | manifest uses a different encoding/field order than assumed | **PARTLY** — key names differ (`prev_root_hex`/`root_hex`, 0-based ids) and `MerkleRoot(B_j)` is absent; the adapter handles the naming, but that alone cannot explain the mismatch |
| (c) | the manifest is not from a real production run / artifact is faulty | **REJECTED** — 30/30 reproduction, 30 distinct tx ids, real block span 13,776,751–13,776,801, 0 reorgs, total cost $1.0489 |

## 7. Decision required (Lead)

The campaign's frozen formula and the deployed pipeline disagree. Options:

1. **Re-freeze on the artifact's construction** — amend the manuscript equation and
   `py/canon/hashing.py` to `r_j = MerkleRoot([r_{j-1}] + B_j)`, publish a new `golden_v2.json`
   (R6: never edit `golden_v1.json`), then re-run P00.6 → 30/30 becomes achievable.
2. **Keep the manuscript formula** and treat the divergence as the **finding**: the campaign measures
   drift between a documented specification and the deployed implementation; P00.6 would close as
   "divergence demonstrated", not as validation.
3. **Obtain the missing `MerkleRoot(B_j)` values** from the authors, so the campaign formula can be
   evaluated on published inputs too (the reproduction above already isolates the chaining as the
   decisive difference).

Whichever is chosen, `py/canon/hashing.py` stays untouched until the Lead decides, and **CR-0005 stays
OPEN** (its A1 evidence remains synthetic-only).

