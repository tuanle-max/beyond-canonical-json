# QA AUDIT — P05d (full-project review as QA + Experiment Lead)

| | |
|---|---|
| Date (UTC) | 2026-11-07 |
| Branch / HEAD | `exp/p02` @ `c6b32fa` + the P05d working tree |
| Scope | every frozen artefact, every experiment artefact, every gate, and the manuscript's claims — re-derived from the files, not from the reports |
| Rule honoured | R2 — **every number below carries its file and the command that produced it**. Where a value could not be re-derived it is marked *not verified*, not guessed |
| Verdict | **Gates PASS, science PASS, manuscript had 4 hard defects (2 critical) — all 4 fixed and rebuilt; 9 items open for the Lead, one of them critical** |

---

## 1. Frozen artefacts — hashes recomputed today

Command: `python -c "hashlib.sha256(open(p,'rb').read())"` over each row of `docs/FREEZE.md`.

| key | file | expected (FREEZE) | recomputed | |
|---|---|---|---|---|
| `protocol_sha` | `docs/EXPERIMENT_PROTOCOL.md` | `fd52a53658e56ce0…` | `fd52a53658e56ce0…` | **OK** |
| `golden_v1_sha` | `vectors/golden_v1.json` | `0785c6cc0ea35eaa…` | `0785c6cc0ea35eaa…` | **OK** (200 vectors) |
| `corpus_sha` | `derived/corpus_v1.1.json` | `24053f221e6c5499…` | `24053f221e6c5499…` | **OK** (7 900 pairs) |
| `pins_digests_sha` | `pins/DIGESTS.json` | `81ab52b51095e17c…` | `81ab52b51095e17c…` | **OK** |
| `mining_sha` | `derived/mining_raw.csv` | `a242ab968a196cf8…` | `a242ab968a196cf8…` | **OK** (400 rows, **simulated**) |
| `ssot_commit_sha` | git object | `5e2b1bf4cf6ab25c…` | resolves | **OK** |
| `manuscript_tex_sha` | `tex/manuscript.tex` | `b9fcc050…` (P05b) | **`b5cd42d18f443bff…`** | **changed by P05d — §6** |
| `manuscript_anon_tex_sha` | `tex/manuscript_anon.tex` | `89daa3ec…` (P05b) | **`0b27fbdf00e48c93…`** | **changed by P05d — §6** |

The four scientific anchors (protocol, vectors, corpus, pins) and the mining frame are intact: **no drift between the
frozen record and the working tree**.

## 2. Corpus and funnel — re-verified from the artefact

`derived/corpus_v1.1.json` (independent checks, not read from the report):

| check | value |
|---|---|
| `Ngen` / `Nacc` / `Nrej` / `Ninvalid` | 7 900 / 7 750 / 150 / 0 |
| `Neq` / `Nneq` / `Nund` | 7 250 / 0 / 500 |
| `Ngen = Nacc + Nrej + Ninvalid` | **true** |
| `Nacc = Neq + Nneq + Nund` | **true** |
| `matches_expected` vs protocol §3 targets | **true**, `mismatches = []` |
| negative controls (NC1–NC5) | 5, `negative_controls_all_neq = true` |

Derived rates used in the paper (recomputed here): coverage `7750/7900 = 0.9810`, rejection `150/7900 = 0.0190`,
abstention `500/7750 = 0.0645`.

## 3. Experimental inventory — every result that exists

All runs are seed 42 and recorded in `runs/manifest.csv` (**19 rows**).

| stage | artefact | result | notes |
|---|---|---|---|
| **E0** salt self-test | `derived/results/e0_salt_selftest.json` | `passed: true` — F1 python==js, F2 py≠js on both committed fields, oracle `F1→Eq` / `F2→Neq (FIELD_MISMATCH: h_payer)` | precondition for E2 |
| **E1** conformance | `derived/results/e1_conformance.json` | golden vectors **200/200 passed, 0 failed** (40 internal_node, 40 leaf_legacy, 40 leaf_v2, 40 root_chain, 20 s2_leaf_v1, 20 s2_leaf_v2); cross-implementation differential **20/20 byte-identical** | robustness half **not executed** |
| **E2** salt drift | `derived/results/e2_drift_ucr.json` | run A (F1 locked): Eq 7 250 / Neq 0 / Abstain 500; run B (F2 independent): Eq 0 / **Neq 7 250** / Abstain 500; salt-divergence **rate 1.0 (7 250/7 250)** | artefact byte-identical across two runs 3 h apart |
| **E3** classifier | `derived/results/e3_classifier.json` | macro-F1 **1.00**; per label P=R=F1=1.00 (D 20/20, O 20/20, E 20/20, P 10/10); exact-match **100/100** [0.9638–1.0]; `UNKNOWN` rate **0.10** (10/100) [0.0490–0.1762]; oracle cross-check 6/6 | 100 batches × 8 events, synthetic injection |
| **E3b** omission look-alikes | `derived/results/e3b_omission_far.json` | **omission FAR = 0.000 (0/60)** [0–0.0596]; look-alikes abstained-UNKNOWN 40/60 = 0.667 | 20 each: delayed event, unexpired SLA, incomplete stream |
| **E4** baselines | `derived/results/e4_baselines.json` | recall: B0 = B1 = B2 = **0.5714** [0.4475–0.6891], B3 = **0.0** [0–0.0513], **Proposed = 1.0 [0.9487–1.0]**; FPR: B0 = B1 = 0.5, B2 = 0.25, B3 = 0, **Proposed = 0** (upper 0.0451 two-sided / **0.0368 one-sided exact**); 70 fault batches + 80 negative batches, identical list for every method | B3 frozen-vector gate 200/200 in 0.01887 s |
| **E5** overhead/scalability | `derived/stats_results.json → e5_overhead_scalability` | 8 cells (m ∈ {100, 500, 1681, 5000} × profile v1/v2). v1 mean **0.0314 / 0.1044 / 0.2670 / 0.8929 s**, per-event **313.9 / 208.7 / 158.8 / 178.6 µs**, peak RSS **0.051 / 0.241 / 0.918 / 2.782 MiB** | wall-clock, single host |
| **Mining** | `derived/mining_raw.csv` + `stats_results.json → mining` | 400 rows, 7 columns; Cohen's **κ = 0.848927**; agreement **0.9175** (367/400) [0.8861–0.9425]; coder-1 labels: non_canonical 253 (0.6325), key_sorted 96 (0.24), canonical_lib 35 (0.0875), undecidable 16 (0.04) | **SIMULATED** — §7 |
| **Legacy pilot audit** | `derived/legacy_validation_real.csv`, `…_eq6.csv` | real DR-TEA mainnet manifest (30 batches, 50 430 events, blocks 13 776 751–13 776 801): campaign formula **0/30 match**; the artifact's own Eq. 6 **30/30 reproduced** | `docs/CR-0006-OPEN.md` — **still OPEN** |
| Bootstrap CIs | `derived/stats_results.json` | **37** Clopper–Pearson proportion blocks + bootstrap (10 000 resamples, seed 42) mean/p95 for 5 methods + 8 E5 cells | proportion blocks reproduce byte for byte; latency blocks are machine-dependent |

Provenance chain is complete: `stats_results.json → provenance.inputs_sha256` lists the six input artefacts and those
digests match the files on disk (verified today).

## 4. Gates re-run today (container `p005`, TeX Live 2023)

| gate | command | result |
|---|---|---|
| canonlint C1–C6 | `make lint-canon LINT_PYTHON=python3` | **6/6 PASS** (C3 = 200/200 golden vectors) |
| test suite | `python3 -m pytest py/canon/tests -q` | **190 passed**, 0 failed, 0 skipped (7 files, 119 test functions) |
| build (camera-ready) | `make build-tex` (2 passes) | **exit 0, 0 errors, 0 undefined references**, **13 pages** |
| build (blind) | `pdflatex tex/manuscript_anon.tex` (2 passes) | **exit 0, 0 errors, 0 undefined references**, **13 pages** |
| PDF integrity | `pdftotext manuscript.pdf \| grep -c '??'` | **0** |
| anonymity | `grep -icE "minh tuan\|dat thanh\|hoai giang\|hou.edu.vn\|phenikaa\|KOET\|MHN2026"` on the blind source | **0** |


## 5. Defect register

Severity: **A** = would mislead a reviewer or break the PDF, **B** = factual inconsistency, **C** = hygiene.

### Found and fixed today (P05d)

| id | sev | defect | evidence | fix |
|---|---|---|---|---|
| **D1** | **A** | `\ref{tab:drift-b}` pointed at a table the P05b merge deleted → **8 undefined references**; the PDF printed **`??`** at 8 places (p. 8, pp. 9–10) | `tex/build/manuscript.log`: `LaTeX Warning: Reference 'tab:drift-b' … undefined` ×8 + `There were undefined references` | ref repointed to the merged `tab:drift-a`; build now reports **0** undefined refs and `pdftotext \| grep -c '??'` = **0** |
| **D2** | **A** | the SDR/UCR/coverage sentence was **duplicated 7×** (root cause: trim row T4 anchors on a heading that survives its own replacement, so every `--trim` run appended another copy) | 7 identical paragraphs (P05c source lines 309–321) | new `collapse_duplicate_paragraphs()` pass + `guard` on the row; verified 1 copy |
| **D3** | **B** | the reference list sat in **two nested `{\footnotesize … }` groups** (T11 applied twice) | P05c source lines 419–420 / 490–491 | T15 collapses to one group; `brace_balance = 0` |
| **D4** | **B** | `\begin{remark}[Status]` still asserted *"All values are placeholders … before 30/12/2026"* — false since P05b | remark text vs `[TBD]` = 0 | replaced by a `[Provenance]` remark stating what is true |
| **D5** | **A** | the fill script was **not idempotent** (D2/D3 are its symptoms) and `--check` did not simulate the edit, so a clean dry run could hide a bad write | `apply_replacements` needed `found == 0` to call a row "already applied"; anchors that survive replacement re-fired | rows may carry a `guard` and `expected="*"`; fingerprint gained **`dangling_refs`** and `invariants_hold` refuses to write while any `\ref` is unresolved; `--check` builds the real post-edit text in memory |

Net effect on the paper: 6 duplicated paragraphs gone (body now ends on **p. 11**, references start on **p. 12**), the 8
`??` gone, the false status remark gone. **No number, table, figure, subsection or bibliography entry was removed** —
`git diff --stat tex/manuscript.tex` = 20 lines (duplicate text deletions + 3 corrections).


### Open for the Lead (not fixed — each needs a decision, not a typo)

| id | sev | item | evidence |
|---|---|---|---|
| **D6** | **A** | `tex/manuscript.tex:144` says *"The legacy construction follows DR-TEA exactly~\cite{drtea}"* and Eq. `eq:rootchain` uses the `0x02` frame, but the real pilot chains differently (predecessor root as leaf 0): campaign formula **0/30**, artifact Eq. 6 **30/30** | `derived/legacy_validation_real.csv` (match=false ×30), `…_eq6.csv` (eq6_match=true ×30, campaign_match=false ×30), `docs/CR-0006-OPEN.md` |
| **D7** | **A** | line 273 describes a *"Robustness corpus: 6,000 documents per implementation, grouped into I-JSON-valid / parser-rejected / parse-strategy divergence"*. **No such artefact exists**, and line 305 says robustness is *"outside the scope of this paper"* — the paper contradicts itself | no file under `derived/results/`; P03b open item 3 |
| **D8** | **B** | line 273 says *"Prevalence uses Wilson intervals"*; every prevalence CI in the artefact is **Clopper–Pearson** | `stats_results.json → mining.*.method = "clopper-pearson"` |
| **D9** | **B** | bibliography entry `artifact` still carries the literal **`[Git SHA]`** placeholder; §7 promises an "anonymous review link" that does not exist | `\bibitem{artifact}` |
| **D10** | **B** | **Figure 1 is never referenced** (`fig:drift` unused), nor are appendix `tab:app-a`/`tab:app-b`; RQ3 promises per-cause P/R/F1, the `UNKNOWN` rate and omission FAR, but the trim removed the tables carrying them (the values exist: macro-F1 1.00, UNKNOWN 10 %, omission FAR 0/60) | label/ref inventory: 24 labels, 7 refs; 3 unused labels, 0 dangling after D1 |
| **D11** | **C** | two artefacts report different overhead means for the same method (`e4_baselines.json` n=150 vs `stats_results.json` bootstrap n=160) — quote one | Proposed: 0.001636 s vs 0.002188 s |
| **D12** | **C** | the P03b field `fpr_upper_one_sided` holds the **two-sided** 97.5 % limit (0.045064); exact one-sided = 0.036754 — both carried with a `naming_caveat` | `stats_results.json → proportions.e4_*` |
| **D13** | **C** | **E5 lives in `stats_pack.py`**, not `run_experiments.py` (P04 allow-list) — two experiment entry points | `TASK_REPORT_P04.md` §8 item 2 |
| **D14** | — | protocol §1, §4, §8–§10 still read `TO FREEZE` | `docs/EXPERIMENT_PROTOCOL.md` |

## 6. What P05d changed, and how to undo it

```bash
python3 scripts/fill_manuscript.py --check --trim   # 16 rows, 5 to apply, 7 duplicates to collapse, 0 dangling refs
python3 scripts/fill_manuscript.py --trim           # applies D1–D4, writes LF, prints the new sha256
python3 scripts/anonymize_manuscript.py             # rebuilds the blind variant, refuses if PII survives
make build-tex                                      # 13 pages, 0 errors, 0 undefined refs
```

| artefact | P05c (pre-P05d) | P05d |
|---|---|---|
| `tex/manuscript.tex` | `b9fcc050497bd4b4…` | **`b5cd42d18f443bff…`** |
| `tex/manuscript_anon.tex` | `89daa3ecd355dfe8…` | **`0b27fbdf00e48c93…`** |
| `tex/build/manuscript.pdf` | `e3839de3…` (13 p, 8 `??`) | **`ba459b280f30c87c…`** (13 p, 0 `??`) |
| `tex/build/manuscript_anon.pdf` | `482ec615…` (13 p) | **`85df7cad57680574…`** (13 p) |

D1/D2/D3 must **not** be reverted (they are wrong output). Only D4 is a wording choice:
`git checkout c6b32fa -- tex/manuscript.tex tex/manuscript_anon.tex` would undo all four together.

## 7. What this project must not claim

1. **The mining numbers are simulated.** `coder2 = controlled noise(coder1)` with the noise level chosen so κ lands in
   the pre-declared 0.80–0.85 band. **κ = 0.8489 validates the estimator, not the field.**
2. **The E1 robustness grid was never run** — no 6 000-document fault corpus exists (D7).
3. **E3/E3b/E4 injections are synthetic by design** (protocol §7): they measure the detector, not a deployment.
4. **The BOO is our own oracle** (Rust, spec-level); it supplies equivalence labels and is not an independent third party.
5. **Latency is single-host wall-clock**; two identical runs at m ≥ 1681 differed by up to ~2× (`TASK_REPORT_P04.md` §8.4).
6. **The real DR-TEA pilot cannot be reproduced by this codebase** (D6) — no "follows DR-TEA exactly" until CR-0006 closes.
7. **`ssot_commit_sha` (`5e2b1bf`) predates the P02–P04 protocol edits**, so `[Git SHA]` must cite the *release* commit (D9).

## 8. Priority for the Lead

| # | decision | why now |
|---|---|---|
| 1 | **D6** — reword, or fix `root_chain` and re-run everything | auditable contradiction with our own artefact; highest reputational risk |
| 2 | **D7** — delete or rewrite the robustness-corpus sentence | claims an experiment that does not exist |
| 3 | **D10** — add one sentence reporting E3/E3b (macro-F1 1.00, UNKNOWN 10 % [4.9–17.6], omission FAR 0/60) or drop the promise | page-neutral, artefact-backed |
| 4 | **D8 / D9** — Wilson → Clopper–Pearson; `[Git SHA]` → release SHA | one-line factual fixes |
| 5 | real double coding → `mining_sha` refresh | blocks any prevalence claim |
| 6 | 13 pages (12 body + references) accepted at P05c; body now ends on p. 11 | formatting only |

