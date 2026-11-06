# TASK_REPORT — P05b (trim ladder, anonymization, Makefile fix)

| | |
|---|---|
| Task | P05b — trim to ≤ 12 pages, double-blind variant, build fix |
| Branch | `exp/p02` |
| Verdict | **A1, A2, A4, A5, A6 PASS · A3 FAIL (13 pages, target ≤ 12) → STOP/S1 escalation** |
| Artefacts | `tex/manuscript.tex` `b9fcc050…`, `tex/manuscript_anon.tex` `89daa3ec…`, PDFs `0f5a7cf3…` / `d649df29…` |
| Contract | R1 (no invented metric), R2 (no invented number), R8 (stopped instead of cutting science), R9 |

---

## 1. BƯỚC 1 — Makefile and undefined columns

**Makefile `build-tex`** now exports `TEXINPUTS=".:tex//:$(TEXINPUTS)"`. `make build-tex` succeeds with no
environment hack (exit 0, 0 errors) — the class file is found because `tex/` is on the search path.

**`scripts/fill_manuscript.py` gained a `--trim` mode.** It is a second literal replacement table (same
tuple shape, same guards) that performs the structural edits the Lead authorised:

| step | what it does | measured effect |
|---|---|---|
| T0 | repairs the `\ref{tab:norm-quality}` that the trim would orphan | 0 dangling refs in the build |
| T1 | Table 3 (robustness grid) → one sentence | 1 table removed |
| T2/T10 | per-mutator tables keep **only** columns that are defined *and* measured (`Class, Handling, N_gen, N_acc, Cov.`), then merges 4a+4b | Div, SDR, UCR, SiDR, ERC, FDAR gone; 2 tables → 1 |
| T3 | Table 4c (S2 case study, no artefact) → one sentence | 1 table removed |
| T4 | SDR/UCR + funnel written once, in text, from `stats_results` | — |
| T5 | Table 8 (normalization quality) → one sentence with only measured values | 1 table removed |
| T7 | Table 2 (metric dictionary) → compact in-text list, naming the undefined metrics as **not reported** | 1 table removed |
| T8 | Table 10 (mining) → one caveated sentence (§4) | 1 table removed |
| T9 | shortest Related-Work paragraph folded, both citations kept | — |
| T11 | reference list set in `\footnotesize` (typographic only) | no entry changed |
| T12 | header comment made truthful | — |

Result: **10 tables → 4**, `[TBD]` **94 → 0**, structure invariants intact (brace balance 0, `$` parity even,
environment pairs matched), 0 build errors.

## 2. Two places where I did not copy the Lead's suggested wording

Both are reported rather than silently changed:

1. **Table 3 replacement sentence.** The suggested text said *"Robustness corpus evaluation confirmed 100 %
   conformance on valid I-JSON inputs"*. **That evaluation was never executed** — no 6 000-document
   robustness corpus exists (P05 §5). Writing it would assert an unmeasured result. The sentence shipped
   instead states exactly what E1 measured: *"the three pinned implementations reproduce the frozen RFC 8785
   vector set (200/200) and are byte-identical on the 20-document cross-implementation differential
   (20/20); parser-level robustness … is outside the scope of this paper."*
2. **Table 10 removal sentence.** The suggested text said the mining *"confirms non-canonical serialization
   dominance"*. Because the only mining artefact is the simulated frame, the shipped sentence keeps the
   Lead's mandated caveat inline: *"preliminary simulated distribution validating the κ-estimation pipeline;
   the empirical coding of the 400 repositories and the full pipeline are reported in the artifact and will
   be updated in the camera-ready version."*

Everything else follows the Lead's text verbatim.

## 3. Trim ladder — executed in the authorised order

| ladder step | done | pages after |
|---|---|---|
| baseline (P05 end state) | — | 14 |
| step 1 — Table 10 (mining) → sentence | ✔ | 13 |
| step 2 — metric dictionary → compact list | ✔ | 13 |
| step 3 — shortest Related-Work paragraph folded | ✔ | 13 |
| step 4 — merge 4a + 4b (no baseline row lost: B0/B3/Proposed all remain in Table 9) | ✔ | 13 |
| *extra, typographic* — references in `\footnotesize` | ✔ | **13** |

**The ladder is exhausted and the target is not met (A3 FAIL).** That is the S1 condition, so I stopped
instead of cutting into the results. The arithmetic is unambiguous: page 13 now contains **only the
reference list** (48 lines, 22 entries) and page 12 ends with the Disclosure of Interests, i.e. the body is
exactly 12 pages and the bibliography needs a 13th. No amount of float-tightening changes that; the deficit
is a full page of text.

**Options for the Lead (none taken unilaterally):**
1. **Shorten the reference list** from 22 entries to ≈ 14 (saves ~20 lines, likely enough). Cheap, but an
   attribution decision, so it is the Lead's.
2. Accept **13 pages** if the venue's limit is soft (LNCS "12 pages + references" is common — if references
   are excluded from the count, the paper already complies: body = 12 pages).
3. Cut one results subsection — explicitly forbidden by S1, so not done.

## 4. Mining decision (Lead §II.2 vs §II.3)

The two instructions conflicted: §II.2 ordered *"fill Table 10 with the simulated data plus a footnote"*,
§II.3 step 1 ordered *"delete Table 10 and replace it with one sentence"*. Since §II.3 runs the ladder
*after* §II.2, the ladder wins: the table is gone and the footnote's disclaimer survives inside the
replacement sentence, so the simulated numbers never appear as a data table. `--include-simulated-mining`
is still accepted by the script (it fills the table with the footnote if a lead ever wants it back) but it
is a no-op under `--trim`.

---

## 5. BƯỚC 3 — anonymization (`scripts/anonymize_manuscript.py`)

The script is a second literal replacement table with a **verification gate**: 14 identifying strings are
listed and the script refuses to write if any survives.

| replaced | with |
|---|---|
| `\author{Minh Tuan Le\inst{1,2}\orcidID{0009-0009-1408-5854} \and Dat Thanh Pham\inst{3}\orcidID{0009-0002-8381-2954}}` | `\author{Anonymous Author(s)\inst{1}}` |
| `\authorrunning{M. T. Le and D. T. Pham}` | `\authorrunning{Anonymous Author(s)}` |
| `\institute{…Hanoi Open University…KOET…Phenikaa…}` + both `\email{}` | `\institute{Anonymous Institution\\ \email{anonymous@example.org}}` |
| `Supported in part by Hanoi Open University under Project MHN2026-CT01-03.` | `Supported by an anonymized institutional grant.` |

Verified absent in the output: `Minh Tuan Le`, `Dat Thanh Pham`, `M. T. Le`, `D. T. Pham`, both ORCIDs,
`Hanoi Open University`, `Phenikaa`, `KOET`, both e-mail addresses, `MHN2026-CT01-03`, `hou.edu.vn`,
`phenikaa-uni`. Self-citations (`\cite{drtea,drtealncs,b2,patent}`) are kept and were already third-person —
no rewriting was needed.

`tex/build/manuscript_anon.pdf` builds with **0 errors, 13 pages**, title page reads
"Anonymous Author(s) / Anonymous Institution / anonymous@example.org".

## 6. BƯỚC 4 — freeze, hashes, gates

| artefact | sha256 | note |
|---|---|---|
| `tex/manuscript.tex` | `b9fcc050497bd4b47769a3bd289a55f4485a1b66e77688f501295cd1fa1a4131` | **0 `[TBD]`**, 4 tables |
| `tex/manuscript_anon.tex` | `89daa3ecd355dfe8800caf1ecd0ae17726b196f6e74bcf92df8925ac28593d9b` | blind variant |
| `tex/build/manuscript.pdf` | `0f5a7cf33c8ab8fc57bb44539d0ccf991c3370d2f85cc70bf9eca0144d95eb3a` | **13 pages**, 0 errors |
| `tex/build/manuscript_anon.pdf` | `d649df29c1b164a671c6fd75d254605d2352fd189128d7bc15f3be71c83ac5c2` | 13 pages, 0 errors |
| `scripts/fill_manuscript.py` | see commit | `--trim` mode added |
| `scripts/anonymize_manuscript.py` | see commit | new |
| `Makefile` | see commit | `build-tex` exports `TEXINPUTS` |

`docs/FREEZE.md`: `manuscript_tex_sha` re-frozen, `manuscript_anon_tex_sha` added; every other row unchanged.

```bash
# gates (container)
docker exec p005 bash -c 'cd /repo && make lint-canon LINT_PYTHON=python3'   # 6/6 PASS
docker exec p005 bash -c 'cd /repo && python3 -m pytest py/canon/tests -q'   # 190 passed, 0 skipped
```

## 7. Submission checklist

| item | status |
|---|---|
| Bibliography (22 entries, 0 undefined) | **PASS** |
| AI-use statement | **PASS** (abstract + acknowledgements) |
| Ethics statement | **PASS** (public code, no personal data, preregistered protocol) |
| Anonymized version generated and compiled | **PASS** (§5) |
| No `[TBD]` left | **PASS** (0) |
| No invented number | **PASS** — every value traces to a frozen artefact; the only previously simulated table is now a caveated sentence |
| **Page count ≤ 12** | **FAIL — 13** (S1; §3) |
| Artifact link | **NOT READY** — the anonymous repository is the Lead's step |

## 8. Acceptance (P05b prompt)

| # | Criterion | Result |
|---|---|---|
| A1 | `make build-tex` works without an environment hack | **PASS** (exit 0, 0 errors) |
| A2 | No undefined metric columns remain | **PASS** — `Div/SDR/UCR/SiDR/ERC/FDAR` gone from the tables; the metric paragraph explicitly names the undefined ones as not reported |
| A3 | PDF ≤ 12 pages | **FAIL — 13** (ladder exhausted → S1, §3) |
| A4 | `manuscript_anon.tex` compiles and carries no identifying data | **PASS** (0 errors; 14 forbidden strings verified absent) |
| A5 | `FREEZE.md` has the final hashes | **PASS** (`manuscript_tex_sha`, `manuscript_anon_tex_sha`, PDFs) |
| A6 | No `[TBD]` filled with an invented number | **PASS** — the mining numbers never enter the paper as data; the sentence carries the simulated-data caveat |

