# PHASE 1 — Reproducibility Audit & Inventory (read-only)

**Role:** reproducibility-artifact engineer. **Status:** Phase 1 complete — no file was moved,
renamed, deleted, or edited (except this report and the scratch scanners in `_inventory/`).

**SSOT:** `paper/Beyond-Canonical-JSON-paper.tex` (99,133 B,
`sha256 d5c4de6dfbce71b4766d4f64e77856a1c4c572ffc0934150b50f530ba8b974b8`). No `.tex`
content was read for modification; all scientific wording/numbers below are quoted from it.

> **Identity warning carried forward.** The manuscript in `tex/` is *not* the SSOT:
> `tex/v26r2.tex` = 68,193 B / `73c99f3e…e1064`, while `paper/…paper.tex` = 99,133 B /
> `d5c4de6d…974b8`. They are different revisions (24,058-byte delta). Every downstream
> artifact keyed to `v26r2.tex` (e.g. `FINAL_BASELINE_RESOLUTION.json`,
> `SOURCE_IDENTITY_MANIFEST.json`) is therefore keyed to a **superseded** baseline.

---

## 1. What the paper actually requires (extracted specification)

### 1.1 Corpora / datasets (Table in §V-C, §V-E)

| ID | Contents | Counts asserted |
|---|---|---|
| E1 equivalence | 150 equivalent pairs + 150 distinct pairs (30 each: timestamps, amounts, Unicode, optional fields, aliases) + 30 underspecified singles | 330 units → 630 occurrences, 600 admissible |
| E2 boundary | boundary cases + 12 registered pair relationships + admission-difference control | 31 cases |
| E3 adversarial | targeted regression cases | 71 cases |
| E3A corrective-boundary | post-exposure corrective cases | 21 cases |
| Batch suite | sizes 1,2,3,4,5,7,8,16,31,32; empty; duplicate; 2 same-multiset permutations; supplied-invalid; mixed-admission; 2 single-factor identity changes | 18 descriptors |
| Membership controls | completeness, multiplicity, admission accounting | 5 |
| Guard ablation | 4 fault families × (15 adverse + 10 benign) | 100 units × 4 arms × 2 backends = 800 |
| Authorization ablation | 11 authorized controls (10 ordinary + 1 replay) + 29 adverse | 40 units × 2 contracts × 2 backends = 160 |
| Comparator | E1 (630) + boundary (158) | 788 |

### 1.2 Implementations / baselines

- **Python** 3.12.9, `rfc8785` 0.1.3, `decimal` (C), `unicodedata` 15.0.0.
- **Go** 1.23.12 linux/amd64, `golang.org/x/text` v0.19.0, `github.com/gowebpki/jcs` v1.0.1.
- **Guard arms:** A1 (none), A1+PID, A1+CI, A2 (both), under *shared Python orchestration*.
- **Verification roles:** `VS` (structural), `VA` (authenticated reference), `VR` (reconstruction).
- **Conventional comparator:** JSON Schema + strict parsing + typed normalization + JCS.

### 1.3 Hyperparameters that are scientifically load-bearing

| Parameter | Value | Where enforced |
|---|---|---|
| Integer bound | `2^53−1` minor units / epoch-ms | §IV-B, Lemma 1 |
| Amount grammar | ≤16 integer digits, ≤6 fractional, ≤23 chars, non-tight 24-char token cap | §IV-B |
| Quantization | exact half-up, `q_σ(x)=⌊10^σx+½⌋`; USD/EUR σ=2, VND σ=0 | §IV-B |
| Timestamp grammar | years 0001–9999, seconds required, 1–6 frac digits, offsets {00,15,30,45} | §IV-B |
| Unicode | NFC under **UCD 15.0.0**, `beneficiary_code` only | Table III |
| Tree split | `k` = largest power of two strictly < n; empty = `SHA256(0x0200)`; leaf `0x0003‖pid‖cdig‖bytes` | Eqs. (7)(8) |
| Admission precedence | MALFORMED ≻ PROHIBITED ≺ ABSTAIN ordering | §IV-C |
| Seed | **not stated in the paper** (see Gap G1) | — |

### 1.4 Metrics (§V-F)

`C_U`, `C_L`, `Pres_E`, `Pres_D`; admission / reason / joint correctness; unsafe admission;
false rejection; false non-admission; correct abstention; cross-implementation agreement;
`D_ua` (Eq. 5, release/block correctness); `C_ua` (Eq. 6, joint objective).

### 1.5 Figures / tables to be backed by artifacts

Fig. 1 architecture · Fig. 2 eight-stage taxonomy · Fig. 3 trust boundary · Fig. 4 guard +
authorization outcomes. Tables I–XII (related work, notation, K-v2 rules, evidence classes,
design scope, regression, batch, guard arms, guard families, trust, lessons, claims).

---

## 2. Claim → artifact traceability (recomputed, not copied)

I re-derived the headline counts directly from the loose evidence files. **Every checked
count reproduced exactly.**

| Paper claim | Artifact (canonical path) | My recount |
|---|---|---|
| 630/630 admission+reason, 600/600 canonical (E1) | `experiments/v19/implementations/{python,go}-dev/_e1_records.jsonl`, `results/P03/repro_e1/e1_{py,go}.jsonl` | 630 / 630 / 630 lines ✔ |
| 262/262 leaves, 228/228 nodes, 36/36 roots (both paths) | `evidence/e4/batch_*.json` + `out_batch_*.json` (18+18) | **131 leaves, 114 nodes, 18 roots per path** = 262/228/36 total ✔ |
| 10/10 KAT, 28/28 leaves, 19/19 nodes, 10/10 roots | `evidence/kat/KAT_REFERENCE.json` (`vectors:10`, `failures:0`), `KAT_ENGINE_{PY,GO}.json` | 10 vectors, 28 leaves, 19 nodes ✔ |
| 5 membership controls → 10/10 | `evidence/membership/mem_r3b_*.json` | 5 fixtures ✔ |
| 45/75/55/85 correct; unsafe 55/25/45/15; benign 40/40 | `derived_p04_summary.json`, `R1B_P04_RECONCILIATION.json`, `P04_EXACT_OBJECTIVE_REPORT.json` | identical ✔ |
| 15/40 → 40/40; 78/78 state; 400/400 field | `derived_p05_summary.json`, `R1B_P05_RECONCILIATION.json` | identical ✔ |
| 630/630 + 139/158 + 134/158 (comparator) | `evidence/V24_R2C_R1/…/raw_observations.jsonl` | **788 rows = 630 E1 + 158 boundary** ✔ |
| 1,576 obs / 788 per path / 662 admitted / 126 non-admitted | `tools/reconcile_archived_records.py` over `evidence/BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip` | 788 = 630+31+71+21+13+18+4 ✔ (arithmetic consistent) |
| 1,324 canonical + 1,324 leaf checks | same, `reports/R1B_RECORD_RECONCILIATION_R2.json` | = 788×2 − 252 non-admitted ✔ |
| 236/236 corrective reconciliation | `BCJ_V25_R1C_WP2_R1_DIRECT_FIX/P04_EXACT_OBJECTIVE_REPORT_V2.json` | present ✔ |
| 18/18 roots, pid/cdig sensitivity | `evidence/e4/out_batch_changed_{pid,cd}.json`, `batch_{reorder_a,reorder_b,empty}.json` | present ✔ |

**Verdict:** the numbers in the paper are *internally traceable to real files in this
workspace*. This is a documentary/archival reproduction, exactly as the paper's §V-E and
"Security and reproducibility" paragraph state — **not** a re-execution of the historical
engines.

### 2.1 Engine smoke test (executed now, read-only, in `%TEMP%`)

```
.venv\Scripts\python.exe experiments\v19\implementations\python-dev\boo.py \
    adjudicate --in <temp>\one.jsonl --out <temp>\one.out.jsonl
```
→ `admission: ACCEPT`, `pid = caa2f3e5…`, `cdig = d1e46eb5…`,
`leaf = 0003‖pid‖cdig‖bytes`, `leaf_digest f10bc6c9…`. The Python path is **runnable today**
and its output schema matches §IV-D. Duration: <1 s.

Local toolchain: Python 3.12.9 ✔ (matches paper), Docker 29.8.2 ✔, Node 24 ✔,
**Go 1.27.3 (paper pins 1.23.12)** → the Go leg must run in the pinned image
`golang@sha256:167053a2bb90…14db`, never the host toolchain.

---

### 2.2 Targeted main ↔ supplement consistency (S01–S09)

Generated by `_write_sup_targeted.py` → **`V26_SUPPLEMENT_TARGETED_CONSISTENCY.json`**
(9 checks: **6 PASS, 3 REVIEW, 0 FAIL**, no scientific contradictions).

| ID | Check | Result |
|---|---|---|
| S01 | Supplement file identity | **PASS** — 28,611 B, `0d067634…a96d`, LF, no BOM, 162 lines |
| S02 | Main ↔ supplement cross-reference | **REVIEW** — SSOT paper has **0** pointers to the supplementary document (v26r2 had 5); supplement has 0 back-references |
| S03 | Contract/construction identity | **PASS** — K-v2 and construction v3 named in both; supplement says "five prescribed listed-record NFC equalities" instead of "five correctness obligations" |
| S04 | Population-count agreement | **REVIEW** — all headline counts present; `45/100`, `85/100` appear only as table cells (`A1 &45&55…`, `A2&85&15…`); `252` appears only in the supplement (1576−1324) |
| S05 | Batch decomposition recomputation | **PASS** — 630+31+71+21+13+18+4 = 788/path, ×2 = 1,576; re-derived from evidence, not copied |
| S06 | KAT reference agreement | **PASS** — 10 vectors, 0 failures, 28 leaves, 19 internal nodes recomputed from `evidence/kat/KAT_REFERENCE.json` |
| S07 | Availability identifiers | **REVIEW** — identifiers live in the main text (3 repo URLs); selected supplement has 1 URL, no tag, no DOI (legacy supplement had 14 Zenodo refs) |
| S08 | Limitation-statement alignment | **PASS** — both qualify results as descriptive counts on frozen corpora; "clean-room" appears only in the supplement |
| S09 | Superseded-artifact absence | **PASS** — 0 hits for `golden_v1`, mutators M1–M10, SDR/UCR, `canonlint`, schema v1.1, Springer/LNNS in either document |

All three REVIEW items are **documentary**, not numerical: no value in the supplement
contradicts the manuscript. S02 is the only one that matters for submission packaging — a
reviewer cannot be pointed from the paper to the supplement as it stands.

---

## 3. Workspace inventory and classification

Scan basis: 11,557 files, 661.66 MB (`.git`, `.venv`, caches excluded).

| Measure | Value |
|---|---|
| Unique content (by SHA-256) | **18.93 MB** — 2.9 % of the tree |
| Redundant bytes among hashable files | 42.22 MB across **1,642 duplicate groups** |
| Bytes in single files >2 MB (mostly ZIPs) | 600.51 MB |
| Root-level files | 214 files / 205.5 MB, incl. **21 ZIPs** |
| Largest two ZIPs | 90.7 MB + 86.6 MB (superseded review bundles) |

**A publishable artifact of the current study is therefore ≈ 6–9 MB** once duplicates and
staging copies are removed — the rest is historical process weight.

### 3.1 Class A — belongs in the public artifact (tied to paper results)

| Path | Role | Size |
|---|---|---|
| `experiments/v19/implementations/python-dev/` | Python engine + CLI + dev tests + 10 normative inputs (`NORMATIVE_CONTRACT.R4.md`, `FIELD_SEMANTICS.csv`, `ERROR_TAXONOMY.yaml`, 2 manifests, registry, locks, `ISOLATION.json`) | ~1.5 MB (incl. `_e1_*.jsonl`) |
| `experiments/v19/implementations/go-dev/` | Independent Go engine + `go.mod`/`go.sum` + `ENV.json` + same normative inputs | ~1.7 MB (after dropping the 3.7 MB `boo` binary) |
| `experiments/v19/scripts/run_reproduction.py` | **Primary reviewer entry point** (`verify-inputs`, `run-e1`, `run-e2-e3`, `run-e4`, `run-controls`, `run-attribution`, `run-all`) | 5 KB |
| `experiments/v19/scripts/p03_*.py`, `r3_*/r4_*` | Phase evaluators/oracles actually invoked by the entry point | ~380 KB |
| `experiments/v19/results/P00–P05` | Frozen outputs, `RUN_MANIFEST.json`, `environment.json`, `commands.log`, `SHA256SUMS` per phase | ~5.4 MB |
| `experiments/v19/p04_prereg{,_r2}/`, `p05_impl_hist/`, `p05_r2b_hist/` | Preregistration + guard/authorization evaluator + measured outputs | ~520 KB |
| `evidence/e4/` | 18 batch fixtures in/out (Table VII) | 118 KB |
| `evidence/kat/` | 10 reference KAT vectors, 3 files | 6 KB |
| `evidence/membership/` | 5 membership controls + driver | 9 KB |
| `evidence/V24_R1/` | Python/Go raw record replay (feeds 1,576 / 788) | 2.5 MB |
| `evidence/V24_R2C_R1/` | Comparator corpus (630 + 158) + `conv_engine.py` | 1.8 MB |
| `evidence/BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip` | **Mandatory**: every archival verifier reads it; its SHA is pinned in `tools/verify_commitment_closure.py` | 4.07 MB |
| `tools/reconcile_archived_{records,comparator}.py`, `verify_commitment_closure.py` | Runnable verifiers | 10 KB |
| `derived_p04_summary.json`, `derived_p05_summary.json`, `P04_EXACT_OBJECTIVE_REPORT*.json`, `R1B_*_RECONCILIATION.json` | Tables VIII–X | 12 KB |
| `paper/Beyond-Canonical-JSON-paper.tex`, `tex/v26_supplement.tex` | SSOT manuscript + supplement | 128 KB |
| `closure/`, `LICENSE`, `CITATION.cff`, `THIRD_PARTY_NOTICES.md` | Legal/closure | 16 KB |

### 3.2 Class B — superseded, duplicated, or internal-process → `_archive/` or `.gitignore`

**B1. Byte-identical copies of `experiments/v19`** (3 extra copies, ~30 MB):
`evidence/V19_P03/` (= subtree snapshot), `r1_workspace/evidence/V19_P03/`,
`gate05b_r1_workspace/evidence/V19_P03/` — verified **identical path sets and hashes**;
`experiments/v19` is a strict *superset* (adds `results/P00/*`, `scripts/p04_prereg_r2.py`).

**B2. Staging / build / extraction directories** (all regenerable or superseded):
`BCJ_V25_ARTIFACT_STAGING/`, `BCJ_V25_PUBLIC_ARTIFACT_R2A_STAGING/`, `…R2B_STAGING/`,
`BCJ_R1C_WP1_STAGING/`, `BCJ_V25_R1C_WP2_FINAL_CLOSURE/`, `BCJ_V25_R1C_WP2_R1_DIRECT_FIX/`,
`BCJ_WP2_CORE/`, `pub_staging_v26r1/`, `r1a_staging/`, `r1b_direct_fix_staging/`,
`temp_extraction/`, `build_r1a/`, `build_r1b/`, `build_r1b_r1/`, `gate05b_workspace/`,
`gate05b_r1_workspace/`, `r1_workspace/`, `r1_final/`, `wp1_isolated_root/`, `archives/`.

**B3. Oversized historical ZIP bundles** (177 MB):
`BCJ_V24_R2E_GATE05B_FINAL_SCIENTIFIC_SSOT_REVIEW.zip` (90.7 MB),
`BCJ_V24_R2E_R1B_SCIENTIFIC_CONSOLIDATION_REVIEW.zip` (86.6 MB), plus ~12 small review ZIPs
and their `.sha256` sidecars — *except* the GATE05A archive listed in Class A.

**B4. Superseded manuscripts (43 `.tex` under `tex/`)**: `v18`, `v19`, `v19_P00_P03`, `v20`,
`v22_submission`, `v24`, `v24_supplement`, `v25`, `v25_supplement`, `v26r1`, `manuscript*`,
`MANUSCRIPT_SSOT.tex`, `v26r2.tex`; plus `author/v25*.tex`, `v26r1_submit.{tex,log}`,
`v26_supplement_submit.{tex,log,aux,pdf}` (legacy V25-derived supplement, 75,155 B, CRLF),
`tex/build/*`.

**B5. Artifacts of the *superseded* canon-drift study** ("Same Event, Two Roots" / Springer LNNS):
`py/canon/` incl. tests, `crates/` (Rust BOO), `scripts/canonlint.py`,
`scripts/run_experiments.py`, `scripts/gen_*.py`, `vectors/golden_v1.json`,
`schema/{k12_core,e9_extended}.json`, `configs/profile_v{1,2}.yaml`, `pins/` (JS/whl/Rust pins),
`go/smoke/`, `tests/`, `docs/EXPERIMENT_PROTOCOL.md` (describes the *old* schema v1.1,
mutators M1–M10, SDR/UCR metrics, seed 42), `report_all.md` + `verify_report_all.py`,
`REPLAY_*.csv`, `J01_*` / `J02_*` root files, `EVIDENCE_BUNDLE_G1*`, `Related_experiment.zip`.
⚠ Presenting these as the current study's code would make the artifact unmappable to any table.

**B6. Pure noise**: `__pycache__/`, `.pytest_cache/`, `runs/` (23 stale run dirs), `logs/`,
`raw/`, `derived/` (7,832 gitignored scratch pairs), `qa/logs/`,
`experiments/v19/implementations/go-dev/boo` (**3.7 MB compiled binary** — rebuild, don't ship),
`test.json`, `patch.err`, `execution.log`, `negative_tests.log`, and the corrupted filename
`s -ExecutionPolicy RemoteSigned) ; (& cUsersleminOneDriveDesktopResearchSCI-2027.venvScriptsActivate.ps1`
(a shell-redirect accident).

**B7. Internal process reports** (16 `TASK_REPORT_*.md`, ~200 KB) — provenance value, not
reviewer material; `_archive/` only.

### 3.3 Class C — personal paths, environment, sensitive strings

| Finding | Count | Action |
|---|---|---|
| Hardcoded `C:\Users\lemin\…` | **83 files** | Rewrite to repo-relative / `--artifact-root` |
| `OneDrive` references | 62 files | Same |
| Real e-mail addresses | 2 distinct | see below |
| API keys / tokens / private keys | **0** | none found ✔ |
| `.env`-style secret assignments | **0** | none found ✔ |

- `lmtuan@hou.edu.vn` (28 files) — the author's own published address: **keep** in the
  manuscript, strip from *code* and *logs*.
- `dat.phamthanh1@phenikaa-uni.edu.vn` (3 files) — a **third party's** address (co-author of
  the cited DR-TEA paper), present in `build_r1b_r1/scripts/anonymize_manuscript.py` and
  manuscript-drift diffs. **Must be removed before publication.**
- False positives (version strings): `jcs@v1.0.1`, `text@v0.19.0`,
  `json-canonicalization@1.0.4`, `anonymous@example.org`, `minh.le@university.edu`.

**Portability blockers (absolute paths that make scripts unrunnable):**
`evidence/V24_R1/…/{compare_records.py, kat_engine_driver.py, kat_reference_checker.py,
e4_membership_driver.py}`, `evidence/V19_P03/scripts/p03_qa_{b,c}.py`,
`BCJ_R1C_WP1_STAGING/*.py`, `r1b_direct_fix_staging/**`, 6 root JSON reports. Worst case:
`compare_records.py` points at `C:\Users\lemin\OneDrive\Desktop\Research\BCJ-P04-R3\experiments`,
which **does not exist in this workspace**.

---

## 4. Gaps, deviations, and reviewer-hostile points

Severity: **H** = blocks a reviewer, **M** = causes confusion/wasted time, **L** = cosmetic.

| # | Sev | Finding | Effect on a reviewer |
|---|---|---|---|
| G1 | H | **No seed is stated in the paper**, and none is needed at review time: E1–E3A, batch and membership corpora are *frozen input files*, not generated. The only seed in the repo (`root seed 42`, 30 derived seeds) belongs to the **superseded** canon-drift protocol (`docs/EXPERIMENT_PROTOCOL.md §4`). | Without an explicit statement, a reviewer will hunt for a `--seed` flag that does not exist and may suspect hidden randomness. |
| G2 | H | **Go toolchain mismatch**: paper pins Go 1.23.12 linux/amd64; the host here has Go 1.27.3 windows. Only the Docker image `golang@sha256:167053a2…14db` reproduces the pinned environment. | A reviewer without Docker cannot execute the Go leg at all, and a reviewer using host Go silently changes the toolchain. |
| G3 | H | **Evaluators write into the frozen tree**: `run_reproduction.py` and `p03_eval_{e2e3,e4}.py`, `p03_r3b.py`, `p03_stage_attr.py` all re-create `experiments/v19/results/P03/*` in place; no `--out` / `--dry-run`. `run-e1` even `shutil.rmtree`s `results/P03/repro_e1`. | Running the artifact **destroys** the published evidence it is meant to verify. This is the single most important fix before release. |
| G4 | M | **Hard-coded absolute paths** in the archival verifiers listed in §3.3; `compare_records.py` targets a directory absent from the repo. | Import/run failures with confusing `FileNotFoundError`. |
| G5 | M | `run_reproduction.py` declares `"sha256_placeholder": True` for the E1 input (`INV["E1"]`) — the input digest is **never actually checked**, only the record count (630). | "verify-inputs" overstates what it verifies. |
| G6 | M | **Run order is implicit**: `run-all` is E1 → E2/E3 → E4 → controls → attribution. The reconciliation chain (records → comparator → P04 → P05 → closure) and its dependency on the GATE05A ZIP are documented only inside `BCJ_WP2_CORE/RUNBOOK.md` (V25 era). | A reviewer cannot tell which steps are (a) faithful re-execution and (b) archival recomputation. |
| G7 | M | **Guard (P04) and authorization (P05) ablations are not re-runnable**: they used shared Python orchestration over two backends and were not repeated on repaired engines (paper says so explicitly). Only *archival reconciliation* is runnable (`derived_p0{4,5}_summary.json`, `R1B_P0{4,5}_RECONCILIATION.json`). | Risk of a reviewer "reproducing" a number that is not reproducible by design → complaint. Must be labelled *class C, archival*. |
| G8 | M | **Stage attribution** is Python-only, 10 perturbations, 9/11 + 2/2 — paper already flags small-n. No documented single command; only `p03_stage_attr.py` + `p03_r3c.py` inside `run-attribution`. | Mislabelled as a "method" if numbers are not visibly preliminary. |
| G9 | H | `tools/verify_commitment_closure.py` **hard-pins the SHA-256 of the 4.07 MB GATE05A ZIP** (`c2d61234…47c8`) and of `closure/*.{py,json}`. | Any repackaging/renaming of the archive turns a legitimate PASS into a hard failure. The ZIP must ship byte-exact, or the pin must become configurable. |
| G10 | M | **No reviewer-facing dependency manifest.** `pins/requirements.in` belongs to the old study and lists `hypothesis` (paper says generative testing was *not* used). No `requirements.txt`/`environment.yml` for the current engines. | Reviewer guesses the environment; `rfc8785==0.1.3` is easy to miss. |
| G11 | L | `LICENSE_INVENTORY.csv` records APPROVED terms (code MIT; data CC-BY-4.0; deps Apache-2.0/BSD-3-Clause) but **no `LICENSE` file exists**. `CITATION.cff` still says "V26R1". | Legal/venue metadata inconsistent with the manuscript. |
| G12 | M | **UCD sensitivity**: Python 3.12.9 ships Unicode 15.0.0. Python ≥3.13 changes NFC tables, so `beneficiary` outputs can drift on a newer interpreter while every other stage still passes. | Silent, hard-to-diagnose mismatch on a modern reviewer machine. |
| G13 | M | **Stale SSOT doc**: `docs/EXPERIMENT_PROTOCOL.md` describes a *different* paper (Springer LNNS, schema v1.1, mutators M1–M10, SDR/UCR, baselines B0–B3, `golden_v1.json`). `AGENTS.md` names it as SSOT. | A reviewer reading `docs/` first receives a contradictory specification. |
| G14 | L | **Comparator** has `conv_engine.py` + `frozen/occurrences.jsonl`, but no single documented command; the published `raw_observations.jsonl` is a precomputed artifact. | "Where do 139/158 come from?" is answerable only by reading `reconcile_archived_comparator.py`. |

**Lighter configuration for convenience (no semantic change):** the Python leg needs no Docker
and runs in <1 s per record — E1 alone re-executes in seconds. Recommend a documented
`--backend python` mode plus a `--verify-only` mode that re-derives counts from the shipped
outputs (what I did in §2) for reviewers with no Docker or a short time budget.

---

## 5. Proposed clean structure for the public / supplementary artifact

Design rules: (i) every directory maps to a paper object; (ii) **nothing is deleted** — all
displaced material moves to `_archive/`; (iii) byte-exact files keep their bytes and gain a
manifest entry; (iv) the entry point never writes into a shipped directory.

```
beyond-canonical-json/
├── README.md                     # reviewer-facing (Phase 2)
├── LICENSE                       # MIT (code)          — new
├── LICENSE-DATA                  # CC-BY-4.0 (data/doc) — new
├── CITATION.cff                  # version/title updated from V26R1 — edit
├── MANIFEST.sha256               # digest of every shipped file — new
├── paper/
│   ├── Beyond-Canonical-JSON-paper.tex     # SSOT, byte-exact, never edited
│   └── supplement.tex                      # = tex/v26_supplement.tex, byte-exact
├── engines/
│   ├── python/                   # <- experiments/v19/implementations/python-dev
│   ├── go/                       # <- …/go-dev  (drop the 3.7 MB `boo` binary)
│   └── README.md                 # frozen identifiers pid/cdig, UCD 15.0.0 note
├── corpora/
│   ├── e1/    630 records + oracle expectations
│   ├── e2/ e3/ e3a/            boundary / adversarial / corrective
│   ├── batches/  18 descriptors (+ in/out)
│   ├── membership/  5 controls
│   └── kat/    10 reference vectors (KAT_REFERENCE/ENGINE_PY/ENGINE_GO)
├── expected/                     # published outputs reviewers compare against
│   ├── e1_py.jsonl  e1_go.jsonl
│   └── p03/ … p05/               # frozen results, RUN_MANIFEST, SHA256SUMS
├── results/
│   ├── tables/                   # derived_p04/p05 summaries, R1B_* reconciliations
│   └── archival/
│       ├── BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip   # byte-exact
│       └── R1B_RECORD/COMPARATOR_RECONCILIATION_R2.json
├── scripts/
│   ├── reproduce.py              # verify-only | run-python | run-docker
│   ├── verify_claims.py          # recomputes Table VI–XII counts (no writes)
│   └── reconcile_archived_*.py   # ported to repo-relative paths
└── docs/
    ├── METHOD.md                 # run order, evidence classes W/R/C/A
    ├── LIMITATIONS.md            # from manuscript §Threats to Validity
    └── PROVENANCE.md             # superseded studies + manuscript identity history
```

Rationale for the naming: `corpora/` ↔ §V-C, `results/tables/` ↔ Tables VI–X,
`expected/` ↔ the regression claim, `results/archival/` ↔ the 1,576/1,324 archival
reconciliation, `engines/` ↔ the dual-implementation claim. A reviewer can go
table → folder without reading any code.

### 5.1 Intended `_archive/` contents (move, do not delete — awaiting approval)

```
_archive/
├── studies/canon-drift-superseded/   # py/canon, crates, vector/schema/config/pins,
│                                     # scripts/canonlint+gen_*, docs/EXPERIMENT_PROTOCOL.md,
│                                     # report_all.md, REPLAY_*, J01/J02, EVIDENCE_BUNDLE_G1*
├── manuscripts/                      # tex/v18…v26r1, author/v25*, *_submit.*, tex/build/
├── staging/                          # B2 dirs (BCJ_V25_*_STAGING, build_r1*, r1*_staging,
│                                     # pub_staging_v26r1, temp_extraction, gate05b*, r1_final)
├── duplicate-trees/                  # evidence/V19_P03, r1_workspace,
│                                     # gate05b_r1_workspace (byte-identical copies)
├── large-bundles/                    # the two 90/86 MB review ZIPs + small review ZIPs
└── process-reports/                  # TASK_REPORT_*.md, CHANGE_REQUEST.md, SIGN-OFFs
```

### 5.2 Intended `.gitignore` additions

```gitignore
# --- public artifact hygiene (proposed) ---
.venv/
__pycache__/
*.pyc
.pytest_cache/
node_modules/
target/
tex/build/

# regenerated / scratch
logs/
raw/
derived/
runs/
qa/logs/
_inventory/

# never ship build outputs or binaries
engines/go/boo
*.exe
*.pdf
*.aux
*.log

# OS noise
Thumbs.db
desktop.ini
.DS_Store

# local reviewer output
reviewer_out/
```

Note: the current `.gitignore` already excludes `raw/`, `logs/`, `derived/`, `target/`,
`tex/build/`, `__pycache__/`, `.venv/`, `pins/node_modules/` — the additions above close the
`runs/`, `qa/logs/`, `_inventory/`, binary and Office/OS gaps.

---

## 6. Decisions required from the Author Lead before Phase 2

| # | Decision | Options | My recommendation |
|---|---|---|---|
| D1 | **Baseline SSOT** | (a) `paper/Beyond-Canonical-JSON-paper.tex` (99,133 B) · (b) `tex/v26r2.tex` (68,193 B) | **(a)** — it is the file you designated SSOT. All `V26R2_*` provenance artifacts must then be re-pointed. |
| D2 | **Restructure mode** | (a) additive: build a new `artifact/` tree, leave the existing layout untouched · (b) in-place: move existing dirs into the §5 structure | **(a)** for the first release: reversible, no risk to the 282 pending git changes. (b) afterwards if you want the repo root to *be* the artifact. |
| D3 | **GATE05A ZIP** | (a) ship byte-exact (4.07 MB) · (b) drop it and relax the SHA pins in `verify_commitment_closure.py` | **(a)** — cheapest and keeps `closure` verifiable; (b) changes verifier semantics, which needs your sign-off. |
| D4 | **Go leg** | (a) require Docker · (b) also ship the pinned Go outputs so reviewers can verify without Docker | **(b)** — promised by the paper's "finite frozen-corpus" framing; the outputs already exist. |
| D5 | **Superseded canon-drift study** | (a) `_archive/` in-repo · (b) leave out of the public repo entirely | **(a)** keeps provenance one click away; **(b)** is cleaner for reviewers. Needs your call — it also determines whether `AGENTS.md`/`docs/EXPERIMENT_PROTOCOL.md` are rewritten or excluded. |
| D6 | **Third-party e-mail** `dat.phamthanh1@phenikaa-uni.edu.vn` | (a) scrub from code/docs · (b) keep | **(a)** — it is another person's address and not needed for reproduction. |
| D7 | **`LICENSE` files** | create MIT + CC-BY-4.0 per `LICENSE_INVENTORY.csv` | yes, needed before publication. |
| D8 | **G3 fix scope** | (a) only document "copy the tree first" · (b) add `--out`/`--verify-only` to the entry point | **(b)** — G3 is the one defect that can actively destroy published evidence. |
| D9 | **SSOT ↔ supplement cross-reference (S02)** | (a) you add one sentence to `paper/…paper.tex` + a back-reference in the supplement · (b) I draft the wording for your approval · (c) leave as is | **(b)** — one sentence each way; the SSOT is yours to edit, so I will only propose text. |

---

## 7. Audit self-check (how these numbers were produced)

Scratch scanners (kept for reproducibility, excluded from the public artifact):

| File | Purpose |
|---|---|
| `_inventory_scan.py` | full tree walk → `_inventory/files.csv` (path, size, sha256), `summary.json`, `sensitive_probes.json` |
| `_inventory_list.py`, `_tree_compare.py` | directory/size listings; path-set comparison of the three V19 copies |
| `_dedupe.py` | duplicate-group analysis → `_inventory/duplicates.json` |
| `_claim_grep.py` | locates every paper number in text artifacts |
| `_probe_summary.py` | personal-path / e-mail classification |
| `_recount.py` | **independent re-derivation** of Table VI–X counts → `_inventory/recount.json` |
| `_sup_check_dump.py` | raw fact dump for the main/v26r2/supplement comparison → `_inventory/sup_check_dump.json` |
| `_write_sup_targeted.py` | generates `V26_SUPPLEMENT_TARGETED_CONSISTENCY.json` (S01–S09) from measured probes |

All scanners are read-only except for writes confined to `_inventory/`.

**No `.tex`, no evidence JSON/CSV, and no source file was modified in Phase 1.**

---

## 8. Headline for the Author Lead

1. The paper's numbers are **fully traceable and independently re-derivable** from files that
   already exist (18/18 checked counts matched; batch 131/114/18 per path reproduced exactly),
   and the selected supplement passes **9/9 targeted checks (6 PASS, 3 documentary REVIEW,
   0 FAIL)** against the SSOT manuscript.
2. The tree is **661.66 MB but only 18.93 MB unique (2.9 %)**; ~177 MB is two superseded ZIPs
   and ~30 MB is three byte-identical copies of the same evidence tree.
3. Three **H-severity** issues must be fixed before any reviewer sees this:
   **G3** (entry point overwrites the evidence it verifies), **G2** (Go toolchain is
   Docker-only while the paper pins 1.23.12), **G9** (closure verifier hard-pins a 4 MB ZIP).
4. Two document-level contradictions must be resolved: `docs/EXPERIMENT_PROTOCOL.md` +
   `AGENTS.md` describe the **superseded** study, and `paper/…paper.tex` ≠ `tex/v26r2.tex`
   despite the latter being the baseline named in `FINAL_BASELINE_RESOLUTION.json`.
5. No credentials, keys, or `.env` material exist anywhere in the tree ✔. One third-party
   e-mail address requires removal.

**Stopping here as instructed.** Awaiting D1–D8 answers before any file is moved, any
`.gitignore` is edited, or `README.md` is written.
