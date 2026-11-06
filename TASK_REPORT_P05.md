# TASK_REPORT — P05 (manuscript fill, bibliography verification, build)

| | |
|---|---|
| Task | P05 — manuscript fill + submission prep |
| Branch | `exp/p02` |
| Verdict | **PARTIAL PASS, escalating A2** — bibliography verified, 25 placeholders filled from frozen artefacts, PDF builds clean (14 pages, 0 errors), `manuscript_tex_sha` frozen. **94 `[TBD]` remain because the measurements behind them do not exist or the metrics have no frozen definition.** |
| Contract notes | R1 (no invented design), R2 (no invented numbers — the central constraint of this task), R4 (hashes recorded), R9 (scoped commits) |

> **THE ONE THING TO READ.** The prompt asked to replace *all* `[TBD]`. 119 placeholders existed; **25 can be
> filled from a frozen artefact under a frozen metric definition, 94 cannot** — not because the work was
> skipped, but because protocol §5 froze only SDR, UCR, omission FAR, CI recall/FPR and overhead, and because
> the per-mutator and per-implementation grids were never executed. Writing numbers there would be
> fabrication (R2). The script fills what it can prove, leaves honest markers for the rest, and this report
> serves the exact list so the Lead can choose between "measure it" and "trim it".

---

## 1. BƯỚC 1 — bibliography: already delivered by the Lead, verified not re-inserted

The working copy of `tex/manuscript.tex` handed over at P05 **already contained** a complete
`\begin{thebibliography}{22} … \end{thebibliography}` block (lines 505–573) with exactly **22** `\bibitem`s
(`rfc8785, rfc9162, rfc7493, rfc8259, drtea, drtealncs, b2, andrian26, patent, cw09, coniks, grigg, miller90,
klees18, uax15, iso8601, ecma, rdcna, vc-di, cyberphone, rfc8785py, artifact`), together with `llncs.cls` and
`splncs04.bst` and the removal of `tex/MISSING_CLS.txt`.

Re-inserting it would have duplicated the block, so instead:

* committed **as delivered** in `f98e96e` (`chore(tex): commit Lead-delivered LNCS class files and
  bibliography block (P05 baseline)`) so that the fill diff is attributable;
* verified by build: the PDF renders a `References` section numbered **1–22** with **zero** undefined-citation
  markers (`pdftotext | grep -c '[?]'` → 0).

All 22 `\cite{}` keys used in the body resolve (`\bibitem` set = cite set), so **A1 is satisfied** without any
edit to the bibliography.

## 2. BƯỚC 2 — `scripts/fill_manuscript.py`

The script is a literal replacement table of `(anchor, replacement, source, expected_count)` tuples:

* an anchor must match **exactly** the expected number of times, otherwise the run aborts (STOP/S3);
* every row carries its provenance string, printed at run time and reproduced in §4;
* after editing, balance invariants are re-checked (`brace_balance`, `$` parity, `\begin/\end{tabular}`,
  `\begin/\end{table}`, bibliography blocks, `\end{document}`) — if any changed, nothing is written;
* `--check` reports without writing; writing is LF-only and the resulting sha256 is printed.

| run | anchors | filled | remaining `[TBD]` |
|---|---|---|---|
| `--check` (dry run) | 18 | 18 would apply, 0 failures | 119 |
| apply | 18 | **18** (25 placeholder instances) | **94** |

## 3. BƯỚC 3 — build

`make build-tex` alone cannot find the class because `llncs.cls` lives in `tex/` while `pdflatex` runs from the
repository root. The working command (no Makefile edit — it is outside the allow-list) is:

```bash
cd /repo
TEXINPUTS=.:tex/: pdflatex -interaction=nonstopmode -halt-on-error -output-directory tex/build tex/manuscript.tex
TEXINPUTS=.:tex/: pdflatex -interaction=nonstopmode -halt-on-error -output-directory tex/build tex/manuscript.tex
```

| | before fill (bibliography in, 119 TBD) | after fill (94 TBD) |
|---|---|---|
| exit code (both passes) | 0 / 0 | **0 / 0** |
| `!` errors in log | 0 | **0** |
| Overfull hboxes | 5 | **5 (identical set — no new ones)** |
| pages | **14** | **14** |
| PDF sha256 | — | `09094f7160799a333afbfc69cefbe1234de49b2b8186a82da07702c2e349df8e` |
| `tex/manuscript.tex` sha256 | — | `6b770ea7b657abbad3e270b2e2857228db172096ccd5620a9abf2ab2f6afce1f` |

**Page count: 14 > 12 target (S2).** This is the Lead's trim decision: no content was deleted, no figure or
table was shrunk, and no prose was touched. For calibration, the pre-fill build (which already contained the
22-entry bibliography) was also 14 pages, so the fill added no pages.

---

## 4. The 25 filled placeholders (complete list, with provenance)

| # | Location | Filled with | Source |
|---|---|---|---|
| 1 | §1 prose, line 57 | `different Merkle roots in all 30 of 30 batches` | E2 salt divergence 7250/7250 = 1.000 (CI 0.99949–1.0) — every batch of the vignette diverges |
| 2 | §3.4 prose, line 274 | `Negative controls: 80 pairs` | `e4_baselines.json → budget.negative_batches` (20 clean + 60 look-alikes) |
| 3 | Table 4a caption | Funnel `N_gen=7,000, N_acc=7,000, N_rej=0, N_und=500` | `corpus_v1.1.json → by_class` sums over M1, M3…M8 |
| 4 | Table 4b caption | Funnel `N_gen=900, N_acc=750, N_rej=150, N_und=0` | `corpus_v1.1.json → by_class` sums over M2, M9, M10 |
| 5–14 | Tables 4a/4b, `Cov.` column | M1…M8 `1.000`; M2, M9 `1.000`; **M10 `0.500`** | coverage = `N_acc/N_gen` per mutator (Eq. `eq:funnel`) |
| 15–18 | Table 8, `canonlint` row | `UCR 0.000`, `0.9810`, `0.0190`, `0.0645` | UCR 0/35 (§5, `e3_classifier.json`) + Cov/Rej/Abst from the corpus funnel |
| 19–21 | Table 9, B3 row | recall `0.0000 [0.0000–0.0513]`, FPR upper `0.0368`, overhead `0.0189` s | `e4_baselines.json` + `stats_results.json` (recall 0/70; exact one-sided CP bound; vector-gate seconds) |
| 22–24 | Table 9, canonlint row | recall `1.0000 [0.9487–1.0000]`, FPR upper `0.0368`, overhead `0.002188` s | `stats_results.json` (70/70 with CP interval; one-sided bound; bootstrap mean latency) |
| 25 | Table 9 caption | `Values from frozen artifacts.` | caption of the table that is now populated |

Two deliberate substitutions worth flagging: the FPR upper bound is the **one-sided** Clopper–Pearson value
`0.0368` (not the two-sided `0.0451` that the P03b artefact happens to store under a misleading field name —
P04 §3.1), and the canonlint latency is the **bootstrap mean** `2.188 ms` from P04, so the manuscript number
is traceable to `stats_results.json` rather than to a single run's wall clock.

## 5. The 94 remaining placeholders — inventory, reason, and remedy

| Table | Remaining | What is missing | Remedy |
|---|---|---|---|
| Table 3 (`tab:conf`) | 13 (12 cells + caption) | The **robustness corpus per implementation** (RFC 8785 official vectors / I-JSON-clean / invalid / `>2^53` × Python/JS/Go) was never executed. P01 measured 200 golden vectors and a 20-document differential, not a robustness grid | Run the robustness corpus (named in the P03 prompt, never supplied); ~1 day of work |
| Table 4a (`tab:drift-a`) | 29 (28 cells + caption) | `Div`, `SDR`, `UCR`, `SiDR` per mutator: `SDR` needs a per-mutator detector run, `SiDR` and `Div` have **no frozen definition** anywhere in the protocol | Freeze the definitions (§5 has only SDR/UCR/FAR/Recall/FPR/Overhead) and authorise a per-mutator aggregation over the sealed corpus |
| Table 4b (`tab:drift-b`) | 13 | same | same |
| Table 4c (`tab:drift-s2`) | 16 | S2 has no per-mutator artefact at all (the sealed corpus is S1) | same, plus an S2 aggregation run |
| Table 8 (`tab:norm-quality`) | 12 | `ERC` and `FDAR` have **no frozen definition**; B0/B1/B2 were never run over the corpus (only over the 100-batch synthetic set, where they have recall/FPR, not ERC/Cov) | Freeze ERC/FDAR, then run B0–B2 over the corpus |
| Table 9 (`tab:ci-quality`) | 1 | caption only — the table itself is fully populated | — |
| Table 10 (`tab:mine`) | 8 | Values exist but come from the **SIMULATED** mining frame; filling them by default would present synthetic prevalence as field data | Replace `derived/mining_raw.csv` with the real coding, then `scripts/fill_manuscript.py --include-simulated-mining` |
| Header comment (line 5) | 1 | The comment `% All [TBD] values will be populated …` is now false | Delete the comment when the last table is filled (a comment, not prose; left in place because it is the manuscript's own bookkeeping) |

**Why the script cannot simply "finish the job".** Three of the missing columns (`SiDR`, `ERC`, `FDAR`, and
the `Div` header) are *undefined* in the frozen protocol: filling them would require me to invent what they
mean, which is design (§ R1). The rest are *unmeasured*: the numbers do not exist in any artefact, and
inventing them would violate R2 — the very rule this paper is about.

### 5.1 Cross-check that no fabricated value slipped in

```bash
# every number in the filled tables must appear in a frozen artefact
python3 - <<'PY'
import json
s=json.load(open('derived/stats_results.json')); c=json.load(open('derived/corpus_v1.1.json'))
print(s['proportions']['e4_Proposed_recall']['point'], s['proportions']['ucr']['point'])
print(c['funnel'], c['by_class']['M10|reject'])
PY
# 1.0 0.0 · {'Nacc': 7750, ...} 150   -> matches Tables 8/9 and the M10 coverage of 0.500
```


---

## 6. BƯỚC 4 — FREEZE update

| key | before | after |
|---|---|---|
| `manuscript_tex_sha` | `pending` | **`6b770ea7b657abbad3e270b2e2857228db172096ccd5620a9abf2ab2f6afce1f`** (P05) |
| built PDF | — | `tex/build/manuscript.pdf`, `09094f7160799a333afbfc69cefbe1234de49b2b8186a82da07702c2e349df8e`, 14 pages |
| `protocol_sha`, `mining_sha`, `corpus_sha`, `golden_v1_sha`, `pins_digests_sha` | unchanged | unchanged (verified) |

`tex/build/` is git-ignored, so the PDF is *not* committed; its hash is recorded here and in `FREEZE.md` so the
Lead can reproduce and verify it. Two `pdflatex` passes over the frozen `.tex` reproduce it byte-for-byte only
on the same TeX Live build (pdfTeX 3.141592653-2.40.25, TeX Live 2023, Debian): PDFs carry timestamps and font
subsetting, so treat the PDF hash as build-evidence, not as a canonical artefact.

## 7. Submission checklist (as far as this task can verify it)

| item | status | note |
|---|---|---|
| Bibliography present and compiled | **PASS** | 22 entries, `References` heading, 0 undefined citations |
| No `[TBD]` in numeric results | **FAIL — 94 remain** | §5 inventory; blocked on metric definitions and missing runs, not on effort |
| Build reproducible | **PASS** | two passes, 0 errors, documented `TEXINPUTS` invocation |
| Page count ≤ 12 | **FAIL — 14** | S2 warning; Lead trims; no content deleted by the agent |
| Anonymization | **NOT READY — §7.1** | names, ORCIDs, affiliations, e-mails and a named funded project are all present |
| Artifact link | **NOT READY** | §3.6 promises "an anonymous review link"; no URL in the source. The artefact (`runs/`, `derived/`, `scripts/`, `Makefile`) is ready to zip; the anonymous repository is the Lead's step |
| AI-use statement | **PASS (present)** | abstract and acknowledgements state AI was used for coding assistance only, with author review and script-generated numbers |
| Ethics statement | **PASS (present)** | "Public code only, rate-limited; no personal data; no human subjects; preregistered protocol" |
| Data availability | **PARTIAL** | `\begin{credits}` is used, but there is no explicit data/artefact paragraph beyond the review-link promise |

### 7.1 Anonymization finding

The source is a **camera-ready** version, not a double-blind submission: `\author{…}` lists names, ORCIDs,
affiliations and two e-mail addresses on page 1, and the acknowledgements name project MHN2026-CT01-03. If the
venue is double-blind the Lead must either submit camera-ready to a single-blind track or produce an anonymized
variant (`\author{Anonymous}`, neutral acknowledgement). The agent did not create that variant: it means editing
author metadata and prose, which the P05 allow-list forbids.


## 8. Acceptance checklist (P05 prompt)

| # | Criterion | Result |
|---|---|---|
| A1 | `tex/manuscript.tex` contains a valid `\begin{thebibliography}` block | **PASS** — 22 entries (Lead-delivered, committed as-is in `f98e96e`), compiled with 0 undefined citations |
| A2 | No `[TBD]` left (except allowed places) | **FAIL by design — 94 remain.** Filling them requires fabricating numbers (R2) or inventing metric definitions (R1). §5 lists every one with its remedy |
| A3 | `make build-tex` succeeds (exit 0) | **PASS via the documented `TEXINPUTS` form** — 2 passes, 0 errors. `make build-tex` itself cannot find `llncs.cls`; the Makefile is outside the allow-list so it was **not** modified (open item §10.5) |
| A4 | `FREEZE.md` has a valid `manuscript_tex_sha`, nothing pending in the main rows | **PASS** — `6b770ea7…`; every other row was already frozen |
| A5 | Container pytest 190/0, canonlint 6/6 | **PASS** (re-run after this task, §9) |
| A6 | No forbidden file touched | **PASS** — `vectors/*`, `pins/*`, `py/canon/*`, `crates/boo/*`, `derived/corpus_v1.1.json` untouched; the only `tex/` change is the placeholder substitution |

## 9. Commands (verbatim) and hashes

```bash
# 1) fill (dry run first, then apply)
python3 scripts/fill_manuscript.py --check          # 18 anchors, 119 [TBD] untouched, invariants OK
python3 scripts/fill_manuscript.py                  # 18 anchors, 25 placeholders filled, 94 remain

# 2) build (llncs.cls lives in tex/, so TEXINPUTS must include it)
cd /repo && TEXINPUTS=.:tex/: pdflatex -interaction=nonstopmode -halt-on-error \
    -output-directory tex/build tex/manuscript.tex      # run twice for \ref and \cite
pdfinfo tex/build/manuscript.pdf | grep Pages           # Pages: 14

# 3) regression gates
docker exec p005 bash -c 'cd /repo && make lint-canon LINT_PYTHON=python3'    # 6/6 PASS
docker exec p005 bash -c 'cd /repo && python3 -m pytest py/canon/tests -q'    # 190 passed
```

| artefact | sha256 |
|---|---|
| `tex/manuscript.tex` (filled, frozen) | `6b770ea7b657abbad3e270b2e2857228db172096ccd5620a9abf2ab2f6afce1f` |
| `tex/build/manuscript.pdf` (14 pages) | `09094f7160799a333afbfc69cefbe1234de49b2b8186a82da07702c2e349df8e` |
| `scripts/fill_manuscript.py` | `5128a0fa221e5d4f7446414daa9e8ae1871434e14ea293e2c3c23089976152a8` |

## 10. What the Lead must decide next

1. **Measure or trim (the 94).** Either authorise a P05b run that (a) freezes the definitions of `SiDR`,
   `ERC`, `FDAR` and `Div` in protocol §5 and (b) aggregates the sealed corpus per mutator plus the robustness
   grid — roughly a day of compute — **or** drop those columns/rows from Tables 3, 4a–4c and 8. Trimming is free;
   measuring needs §5/§6/§7 amendments and a new `protocol_sha`.
2. **Real mining coding**, then `python3 scripts/fill_manuscript.py --include-simulated-mining` and a
   `mining_sha` refresh (P04 decision 1). The flag exists precisely so this is one command.
3. **Trim to ≤ 12 pages** (currently 14): the Lead's call; nothing was deleted by the agent.
4. **Anonymity variant** if the venue is double-blind (§7.1).
5. **`make build-tex`** should export `TEXINPUTS := .:tex/:` so the documented target works as written. The
   Makefile is outside this allow-list, so it is flagged, not edited.

