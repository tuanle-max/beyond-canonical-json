# G3_AUDIT — MANUSCRIPT_SSOT.tex

## 1. Compile check — BLOCKED

`pdflatex tex/MANUSCRIPT_SSOT.tex` (MiKTeX 25.12) stops with
`! LaTeX Error: File 'ieeeaccess.cls' not found.` → `! Emergency stop.` → **no PDF**. `ieeeaccess.cls` is IEEE-distributed and is neither in `tex/` (which holds only `llncs.cls`, `splncs04.bst`) nor in TeX Live; no stub class was created because it would change formatting and leave `\history`, `\corresp`, `\EOD`, `\PARstart` undefined. Consequently the PDF-level checks (page render, `??` scan, Table J02 display) could not run; the static checks below stand in for them.

Source-structure proxy (what a successful run would need to hold): {'brace_balance': 0, 'dollar_parity': 0, 'env_mismatch': 'none', 'begin_document': 1, 'end_document': 1}.

## 2. Cross-reference check (static)

- labels: 15 (distinct 15); duplicate labels: none
- \ref targets: 8; **dangling** (ref without label): none
- labelled anchors never referenced: sec:conclusion, sec:discussion, sec:introduction, sec:methods, sec:model, sec:related, sec:results
- `rem:a0-injective` referenced from text: **YES**

| table | label | cited in text |
|---|---|---|
| table | `tab:related_work` | YES |
| table | `tab:threat_mapping` | YES |
| table | `tab:j01` | YES |
| table | `tab:j02` | YES |
| table | `tab:baselines` | YES |

## 3. Bibliography check (static)

- `drtea` present: **True**; cited: **True**
- `drtealncs` present: **False** (must be absent)
- bibitems: 18; distinct cited keys: 15
- citations without a bibitem: none
- **bibitems never cited**: ['artifact', 'rfc7493', 'rfc8259']

## 4. Anonymity check (static)

- author block: \author{\uppercase{Anonymous Author(s)}}
- address: \address[1]{Anonymous Institution, City, Country}
- grant line(s): \tfootnote{This work was supported by an anonymized institutional grant.} | This work was supported by an anonymized institutional grant. AI-assisted coding was used for harness development and literature synthesis; all code was author-reviewed, all formal models were author-derived, and all numerical results were produced by executed scripts from a frozen protocol.
- PII-ish hits: {'M. T. Le': 3, 'D. T. Pham': 3, 'H. G. Nguyen': 1}
- email-like strings: ['anonymous@example.org']
- biography markers: {'IEEEbiography': 0, 'biograph(any)': 1}

## 5. A0 unsafe-collapse value (source)

- `12/150` occurrences: **0**
- row: `Unsafe Collapse & 0/150 & 0/150 & 0/150 & 0/150 & 0/150 \\`

## 6. Findings requiring the Lead Author

1. **Compile blocker** — supply `ieeeaccess.cls` (IEEE Access template) next to the manuscript, then re-run the two passes.
2. **`rem:a0-injective` is never `\ref`'d** — add e.g. `(see Remark~\ref{rem:a0-injective})` in the RQ3 paragraph if the text must point at it.
3. **Three bibitems are never cited**: ['artifact', 'rfc7493', 'rfc8259'] — either delete them or cite them in the text.
4. **Self-citation names** — references name `M. T. Le`, `D. T. Pham`, `H. G. Nguyen` (drtea, b2, artifact). Standard third-person self-citation, but they identify the authors; the `artifact` entry in particular names them as authors of this campaign's artifact. Confirm the IEEE Access double-blind policy (anonymise or keep).

