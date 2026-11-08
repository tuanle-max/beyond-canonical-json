# R2B — Minimal Real-Implementation Replay (140 cases)

Status: **PARTIAL / GATE NOT MET FOR THE FULL STACK**. The 140-case manifest and a real-`rfc8785`
canonicalization cross-check were completed; the semantic and commitment legs of the "actual stack" do
not exist in this repository for the SSOT business model.

## 1. Why the full replay is not executable

The task asks to run the cases through "Python adapter → Rust BOO ($\beta_S$) → Typed Transform ($T_S$)
→ JCS", a JavaScript adapter, and a Merkle verifier, via "the actual canonlint CLI or Python API". The
only code that exists in this tree implements a **different** model:

| requested component | what actually exists here | can it run the SSOT J-cases? |
|---|---|---|
| Rust BOO $\beta_S$ | `crates/boo/src/equiv.rs::equivalent(Record, Record)` / `equivalent_extended` | **No** — it evaluates the K-12/E9 payment `Record` (S1/S2) schema, not the SSOT typed profile (Timestamp/Amount/Unicode/Null/Schema-Aliases over payment + credential docs). Feeding it the J-cases would fail to deserialize. |
| Typed transform $T_S$ | only `scripts/jcommon.py` (the mock simulator authorised at G4) | n/a — no Rust/JS independent implementation |
| JavaScript adapter | none for the SSOT model | **No** |
| Merkle verifier | `py/canon/pipeline.py::merkle_root` — domain-separated `H(0x01||L||R)` tree with odd-node promotion, for the LNNS S1/S2 records | **No** — J04's mock uses a plain `sha256(left||right)`/last-duplication tree |
| canonlint CLI | `scripts/canonlint.py` — six pin/golden-vector/CI checks for the LNNS pipeline | **No** — it is not a semantic oracle |

The J01–J04 artifacts were produced by `scripts/harness_j_block.py` (a **mock**), which the G4 task
explicitly authorised because "the actual Rust BOO and Py/JS adapters are not fully available".

## 2. What was actually executed (and what was not)

- **Task 1 (manifest): DONE** — `derived/results/r2b_sample_manifest.json`, 140 cases:
  * 50 equivalent pairs (18 Amount/Units numeric boundaries, 18 Timestamp/Precision, 14 Unicode NFC/NFD);
  * 50 non-equivalent pairs (same stratification);
  * 20 ambiguous cases;
  * 10 profile-mismatch + 10 regression cases. Note: `j02_ablation.json` and `j03_controls.json` store
    only **aggregate counts**, not case records, so these 20 were re-derived via the same deterministic
    generator (`J.equiv_pair(…)`, seed 42) that the counts were computed from — documented in the manifest.
- **Task 2 (replay): PARTIAL** — the only actual, independently implemented code path that applies to
  these inputs is the pinned third-party RFC 8785 canonicalizer (`rfc8785.dumps`). Every defined typed
  value produced by the simulator was canonicalized with it:
  * **220/220 defined values match** the simulator's canonical form.
  * `Rust BOO`, `JS adapter`, `Merkle verifier`: recorded per case as `NOT_AVAILABLE`, not simulated-and-
    labelled-as-actual.
- **Task 3/4**: see `derived/results/r2b_replay_results.json` (case-level) and §3 below.

## 3. Match rate and gate

| layer | outcome |
|---|---|
| JCS canonicalization (actual `rfc8785` lib) | **220/220 (100%)** |
| Semantic oracle ($\beta_S$) — independent implementation | **NOT AVAILABLE** |
| Typed transform ($T_S$) — independent implementation | **NOT AVAILABLE** |
| JS adapter | **NOT AVAILABLE** |
| Merkle verifier (for the J04 construction) | **NOT AVAILABLE** |

**Gate conclusion:** the R2B gate ("≥ 95% match so that we can claim the independently implemented
pipeline reproduced the expected semantic decisions and commitment outcomes") **cannot be claimed**,
because the semantic and commitment legs have no independent implementation in this repository. Only the
byte-canonicalization layer is independently verified (100% over the 220 defined values). A claim
restricted to *"the mock's canonical form is RFC 8785-conformant"* is supported; the broader claim about
semantic decisions is not.

## 4. `CLAIM_EVIDENCE_MATRIX.csv`

Not amended with R2B pointers: adding a "full-stack replay confirmed" row would be false. If desired, the
one honest addition is: *"JCS canonicalization conforms to RFC 8785 on the 140-case R2B sample (220/220)"*,
sourced from `derived/results/r2b_replay_results.json → jcs_layer`.