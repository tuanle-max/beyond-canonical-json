# TASK_REPORT — P05c (finalization: anonymization, freeze, submission readiness)

| | |
|---|---|
| Task | P05c — final freeze; **no content removed** |
| Branch | `exp/p02` |
| Lead decision applied | 13 pages (12 body + 1 bibliography) **accepted** to preserve scientific integrity; the ≤ 12 target is withdrawn at P05c |
| Verdict | **C1 PASS · C2 PASS · C3 PASS · C4 PASS · C5 PASS** (only the external artefact link is outstanding, and it is the Lead's step) |

---

## SUBMISSION READINESS CHECKLIST

- [x] **Manuscript length: 13 pages** — 12 pages of body + 1 page of references. Accepted by the Lead for
      scientific integrity; manual formatting adjustment at camera-ready is the Lead's step.
- [x] **All empirical `[TBD]` placeholders filled with artefact-backed data** — 0 remain (was 119 at P05
      entry). Every value traces to `derived/stats_results.json`, `derived/results/*.json` or
      `derived/corpus_v1.1.json`; the cells whose metric the protocol never defined were removed, not
      guessed, and the metric paragraph says so explicitly.
- [x] **Anonymized version generated and verified** — `tex/manuscript_anon.tex`
      (`89daa3ec…`), built to `tex/build/manuscript_anon.pdf` (`087e7927…`), 13 pages, 0 errors.
      `grep -iE "minh tuan|dat thanh|hoai giang|hou.edu.vn|phenikaa|KOET|MHN2026"` on the blind
      source returns **0 matches** (the script itself refuses to write while any of its 15 guarded
      strings survives).
- [x] **Bibliography contains all 22 required items, properly formatted** — one
      `\begin{thebibliography}{22} … \end{thebibliography}` block, 22 `\bibitem`s, **0 undefined
      citations**, `References` renders as entries 1–22.
- [ ] **Anonymous artefact repository link (Zenodo/GitHub)** — *Lead to provide.* The artefact itself is
      ready to be zipped (`runs/`, `derived/`, `scripts/`, `configs/`, `pins/`, `Makefile`); §3 lists the
      contents and the hashes a reviewer can check.
- [x] **AI-use statement included** — abstract ("AI used for code assistance only, author-reviewed,
      script-generated numbers") and the acknowledgements repeat it.
- [x] **Ethics and data-availability statements present** — "Public code only, rate-limited; no personal
      data; no human subjects; preregistered protocol" plus the release promise in §3.6.

---

## 1. BƯỚC 1 — manuscript and bibliography verification

| check | result |
|---|---|
| `\begin{thebibliography}{22}` / `\end{thebibliography}` | 1 / 1 |
| `\bibitem` count | **22** |
| `\cite` keys | 19 distinct, **0 undefined** |
| bibitems not cited by `\cite` | 3 (`cyberphone`, `rfc8785py`, `artifact`) — they are *artefact/tool provenance* entries, printed in the list by design; nothing is lost |
| `[TBD]` / `[to be measured]` | **0 / 0** |
| `make build-tex` | **exit 0, 0 errors, 13 pages** |
| overfull hboxes | 5 (identical set as the pre-fill build — none introduced by the agent) |

## 2. BƯỚC 2 — anonymized variant

`scripts/anonymize_manuscript.py` (updated at P05c: the guard list now also carries `Hoai Giang`, so it is a
superset of the Lead's `grep` pattern).

| replacement | value |
|---|---|
| author block (names + 2 ORCIDs) | `\author{Anonymous Author(s)\inst{1}}` |
| running head | `\authorrunning{Anonymous Author(s)}` |
| institute (2 affiliations, 2 e-mails) | `\institute{Anonymous Institution \email{anonymous@example.org}}` |
| grant | "Supported by an anonymized institutional grant." |

`\cite{drtea,drtealncs,b2,patent,…}` are **preserved** and already third-person, so scientific context is
intact (P05c step 2.3).

| check | result |
|---|---|
| build `manuscript_anon.tex` | **exit 0, 0 errors, 13 pages** (same as the main manuscript) |
| `grep -iE "minh tuan\|dat thanh\|hoai giang\|hou.edu.vn\|phenikaa\|KOET\|MHN2026"` | **0 matches** |
| script self-verification (15 guarded strings) | clean |
| structure invariants (brace balance, env pairs, bibliography, `\end{document}`) | unchanged |

---

## 3. BƯỚC 3 — final freeze

| artefact | sha256 | canonical? |
|---|---|---|
| `tex/manuscript.tex` | `b9fcc050497bd4b47769a3bd289a55f4485a1b66e77688f501295cd1fa1a4131` | **yes** |
| `tex/manuscript_anon.tex` | `89daa3ecd355dfe8800caf1ecd0ae17726b196f6e74bcf92df8925ac28593d9b` | **yes** |
| `tex/build/manuscript.pdf` | `6e591e9bc9a634f78fa696757119df3b757758e514d76416e501c86ca14cf45b` | build evidence only |
| `tex/build/manuscript_anon.pdf` | `087e792791ca2d8996cdd944a9e0f0985a714d0458f3283e685abd04fbae340b` | build evidence only |

`docs/FREEZE.md` rows `manuscript_tex_sha` and `manuscript_anon_tex_sha` carry the two `.tex` hashes (the
P05b values were reproduced byte-for-byte at P05c, which is itself evidence that the fill and the
anonymization are deterministic). The PDF digests are recorded in the row notes with an explicit caveat:
**`pdflatex` embeds a creation timestamp and subset fonts, so a PDF hash changes on every rebuild even when
the `.tex` is identical** — the `.tex` hash is the one to quote in a submission system.
`protocol_sha`, `corpus_sha`, `golden_v1_sha`, `pins_digests_sha`, `mining_sha` are untouched (finalized at
P04).

### 3.1 What a reviewer can check from the artefact

```bash
python3 scripts/fill_manuscript.py --check --trim     # reports, writes nothing
python3 scripts/anonymize_manuscript.py --check       # reports the 4 substitutions, writes nothing
make build-tex                                        # 13 pages, 0 errors
docker exec p005 bash -c 'cd /repo && make lint-canon LINT_PYTHON=python3'   # 6/6 PASS
docker exec p005 bash -c 'cd /repo && python3 -m pytest py/canon/tests -q'   # 190 passed
python3 scripts/stats_pack.py                         # reproduces every CI in the manuscript
python3 scripts/mining.py                             # reproduces the mining frame byte for byte
```

## 4. BƯỚC 4 — commit

`chore(final): finalize anonymization, freeze manuscript hashes, and prepare submission checklist (P05c)` —
contains `scripts/anonymize_manuscript.py` (guard list widened), `docs/FREEZE.md` (final rows, PDF caveat)
and this report. **No scientific content, table, figure, subsection or `\bibitem` was removed in P05c**; the
manuscript `.tex` hash is unchanged from P05b, which proves it.

## 5. Acceptance (P05c prompt)

| # | Criterion | Result |
|---|---|---|
| C1 | Both builds succeed with 0 errors | **PASS** — `manuscript.tex` exit 0 / 0 errors; `manuscript_anon.tex` exit 0 / 0 errors |
| C2 | Page count 13 and **no scientific content deleted** | **PASS** — 13 + 13 pages; the `.tex` hash did not move at P05c |
| C3 | Anonymization grep returns 0 PII matches | **PASS** — 0 matches; script guard covers a superset of the grep pattern |
| C4 | `docs/FREEZE.md` carries the final manuscript hashes | **PASS** — both `.tex` hashes, PDFs noted as build evidence |
| C5 | `TASK_REPORT_P05c.md` checklist complete except the external link | **PASS** — one open box: the anonymous repository URL (Lead) |

## 6. Handover — what remains with the Lead

1. **Artefact link** (Zenodo or anonymous GitHub): the zip should contain `runs/`, `derived/`,
   `scripts/`, `configs/`, `pins/`, `Makefile`, `docs/EXPERIMENT_PROTOCOL.md` — with `derived/mining_raw.csv`
   replaced by the real double coding (P04 decision 1) and `mining_sha` refreshed.
2. **Page-13 formatting**: manual spacing / reference trimming, or the venue's "12 pages + references" rule.
3. **Mining replacement**: after the real coding, `python3 scripts/fill_manuscript.py --trim` then
   `python3 scripts/anonymize_manuscript.py`, refresh the two `.tex` hashes, rebuild.
4. **Final visual check of `manuscript_anon.pdf` page 1** (the agent cannot look at the PDF the way a human
   does; the grep and the programmatic guard are strong, but a 10-second eyeball is the last line of defence).

