# TASK_REPORT — P05e (integrity pass, E3/E3b insertion, definitive freeze)

| | |
|---|---|
| Task | P05e — close D6, D7, D8, D9, D10 of `docs/QA_AUDIT_P05d.md`; definitive freeze |
| Branch | `exp/p02` |
| Commits | `55fc877` (content: D6/D7/D8/D10 + E3/E3b table), `eadbb07` (definitive freeze: SHA tick, protocol, FREEZE) |
| Verdict | **A1–A5 PASS** with one reported deviation: **the paper is 14 pages, not 13** (§5) |
| Rule honoured | every number inserted below is copied from a frozen artefact; the three places where the prompt's wording was adapted are listed in §1, §2 and §4, not hidden |

---

## 1. BƯỚC 1 — D6, the DR-TEA divergence (A2)

`tex/manuscript.tex`, §4.1 "Leaf and root-chain formats (S1)". The sentence
*"The legacy construction follows DR-TEA exactly~\cite{drtea}: …"* is gone (`grep -c` = **0**) and is replaced by the
Lead's text, which (i) keeps the seven-field K-12 core citation, (ii) names Eqs. 3–5 as **our campaign
specification**, and (iii) records the CR-0006 finding — *0/30 for the campaign formula vs. 30/30 for the artifact
formula* — as the motivating divergence.

**Adaptation (reported):** the Lead's paragraph was inserted *in front of* the symbols it introduces, so the
definitions `$h_i = H(\mathrm{JCS}(e_i))$`, `$R_i$`, `$\mathit{status}_i$` were kept as a lead-in
("…, the campaign formats are") before the `align` block. Without them Eqs. 3–5 would reference undefined symbols.
Equations 3, 4 and 5 are byte-identical to P05d.

## 2. BƯỚC 2 — D7, the fabricated robustness corpus (A3)

`grep -c "6,000 documents" tex/manuscript.tex` → **0**. The clause is replaced by

> "Parser-level robustness on malformed I-JSON~\cite{rfc7493} inputs is outside the scope of this semantic-drift
> evaluation and is delegated to the underlying RFC~8785 implementations' native test suites."

**Adaptation (reported):** the `~\cite{rfc7493}` is retained inside the Lead's sentence so the RFC 7493 entry keeps a
citation trail; the meaning is unchanged.

## 3. BƯỚC 3 — D10, E3/E3b now reported (A4)

Inserted immediately before `\subsection{RQ4: …}`: one paragraph plus Table `tab:classifier` (the 5th table of the
paper; LaTeX numbers it 5, as the prompt assumed). Every cell is copied from the frozen artefacts:

| table row | value | artefact field | matches QA audit |
|---|---|---|---|
| Macro-F1 (E3) | 1.000 | `e3_classifier.json → macro_f1` | yes |
| Exact-match (E3) | 100/100 [0.9638–1.0000] | `→ exact_match` (k=100, n=100) | yes |
| `unknown` rate (E3) | 10/100 [0.0490–0.1762] | `→ unknown_rate` (k=10, n=100) | yes |
| Omission FAR (E3b) | 0/60 [0.0000–0.0596] | `e3b_omission_far.json → omission_far` (k=0, n=60) | yes |

## 4. BƯỚC 4 — D8/D12, statistical terminology

`grep -c Wilson` → **0**. The sentence now reads: *"Recall and FPR bounds use Clopper–Pearson 95% intervals; FPR
upper bounds are reported as one-sided 95% limits (e.g., 0.0368 for 0/80)."*

**Correction (reported):** the prompt's example said *"0.0368 for 0/70"*. The artefact value 0.036754 is the
one-sided Clopper–Pearson bound for **k=0, n=80** (`stats_results.json →
proportions.e4_*_fpr_upper_one_sided_exact`, `n: 80`); for 0/70 the bound is 0.0419. The denominator in the paper was
corrected to 0/80 rather than changing the number.

## 5. DEVIATION — page count is 14, not 13

| | P05d | P05e |
|---|---|---|
| pages | 13 (12 body + 1 reference page) | **14 (12 body + 2 reference pages)** |
| errors / undefined refs / `??` | 0 / 0 / 0 | **0 / 0 / 0** |

The D6 paragraph (+7 lines), the D10 paragraph and Table 5 (+~16 lines) pushed the reference list from page 13 onto
pages 13–14. Nothing was cut to compensate: the P05e prompt forbids removing content and the trim ladder was already
exhausted at P05c. Levers left, all Lead-side: (a) shorten the reference list from 22 to ~14 entries, (b) accept 14
pages, (c) manual spacing (`\vspace`, `\floatsep`, `\setlength{\parskip}`) at camera-ready.

## 6. BƯỚC 5 — SHA and protocol freeze

* `[Git SHA]` occurrences: **2** (methods paragraph and the `artifact` bibliography entry) → both now read
  `\texttt{55fc877}`. Resolved by `scripts/fill_manuscript.py` row T20, which reads
  `git rev-parse --short=7 HEAD`; the variable `P05E_DEFER_SHA=1` defers the tick by one commit so the cited commit
  is the one holding the final text.
  * **Honest note:** `55fc877` is the content commit. `git show 55fc877:tex/manuscript.tex` still carries the
    placeholder; the token substitution is the next commit (`eadbb07`), whose manuscript differs from `55fc877`'s by
    that token only. A commit cannot contain its own id, so this is the closest achievable citation.
* `docs/EXPERIMENT_PROTOCOL.md`: **0 `TO FREEZE` tokens** remain (6 replaced + header rewritten), per step 5.3. The
  protocol holds no `[Git SHA]` placeholder, so nothing was substituted there.
* `protocol_sha` refreshed to `4391bc1d…` (A5 asked only for the two manuscript hashes; leaving the protocol hash
  stale after editing the protocol would have been a new integrity defect).

## 7. BƯỚC 6 — re-run, build, definitive freeze

```bash
python3 scripts/fill_manuscript.py --trim     # last pass: 1 row (the SHA tick), 0 failures
make build-tex                                # 2 passes, exit 0
python3 scripts/anonymize_manuscript.py       # RESULT: PASS
TEXINPUTS=".:tex//:" pdflatex -output-directory tex/build tex/manuscript_anon.tex
```

| artefact | sha256 |
|---|---|
| `tex/manuscript.tex` | `ef4124f7b53771fda48aef8aea65ae5e043a8cc3af423a8411e5ea3150ea9ab5` |
| `tex/manuscript_anon.tex` | `526f41a27f94fe7a37e5ca5b407902d93191e99b29c7f97f6cc8839e94f4ae91` |
| `tex/build/manuscript.pdf` | `e12f73c8…` (14 p, 0 errors, 0 undefined refs, 0 `??`) |
| `tex/build/manuscript_anon.pdf` | `77afa1c3…` (14 p, 0 errors, 0 undefined refs, 0 `??`) |
| `docs/EXPERIMENT_PROTOCOL.md` | `4391bc1db48d457ca229827ec98ec447a4c5440d19d1e61219451a05444a9602` |

`docs/FREEZE.md` rows `manuscript_tex_sha`, `manuscript_anon_tex_sha`, `protocol_sha` updated; the four scientific
anchors (`golden_v1_sha`, `corpus_sha`, `pins_digests_sha`, `mining_sha`) and `ssot_commit_sha` are untouched.

## 8. Acceptance

| # | Criterion | Result |
|---|---|---|
| A1 | PDF builds, no `??`, no `TO FREEZE` in the protocol | **PASS** — 0 errors, 0 undefined refs, `pdftotext \| grep -c '??'` = 0, `grep -c 'TO FREEZE' docs/EXPERIMENT_PROTOCOL.md` = 0 |
| A2 | §4.1 states the CR-0006 divergence | **PASS** — 0 occurrences of "follows DR-TEA exactly"; the paragraph names CR-0006 with 0/30 vs 30/30 |
| A3 | §4.5 no longer claims 6 000 documents | **PASS** — 0 occurrences |
| A4 | §5.4 carries Table 5 matching the QA audit | **PASS** — 4/4 cells match `e3_classifier.json` / `e3b_omission_far.json` |
| A5 | FREEZE holds the latest manuscript + anon hashes | **PASS** — plus `protocol_sha` (§6) |
| — | Step 6.2 asks for 13 pages | **NOT MET — 14 pages**, §5 |

## 9. Gates after the freeze

`make lint-canon LINT_PYTHON=python3` → **6/6 PASS**; `python3 -m pytest py/canon/tests -q` → **190 passed**,
0 skipped, both re-run against the frozen tree.

## 10. Open items (unchanged by P05e)

1. Mining labels remain simulated → `mining_sha` refresh after the real double coding.
2. `fig:drift`, `tab:app-a`, `tab:app-b` still unreferenced (cosmetic leftovers of D10).
3. Overhead quoted from two artefacts with different n (D11); `fpr_upper_one_sided` naming caveat (D12).
4. 14 pages (§5) and the anonymous artifact link (D9) — both Lead-side.

