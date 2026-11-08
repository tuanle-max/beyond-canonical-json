# SUBMISSION_CHECKLIST — IEEE Access (G4)

Status legend: **DONE** = verified in the source; **BLOCKED** = cannot be completed from this tree;
**MISSING** = not in the repository and must be supplied by the author (this agent will not invent it).

| # | Item | Status | Evidence / required action |
|---|---|---|---|
| 1 | Source and PDF agree | **BLOCKED** | `pdflatex` fails with `File 'ieeeaccess.cls' not found` → no PDF exists (`docs/G3_AUDIT.md` §1). Supply the IEEE class, run two passes, then diff the rendered text against the source. |
| 2 | AI disclosure in Acknowledgment | **DONE** | `tex/MANUSCRIPT_SSOT.tex` L327: "AI-assisted coding was used for harness development and literature synthesis; all code was author-reviewed, all formal models were author-derived, and all numerical results were produced by executed scripts from a frozen protocol." |
| 3 | Author biographies ready for camera-ready but hidden in the review copy | **MISSING** | The file currently only contains `% Biographies removed for IEEE Access double-blind peer review.` (L391). No `IEEEbiography` blocks exist. The author must write the biographies and keep them commented out for review, uncommented for camera-ready. |
| 4 | Cover letter explaining novelty vs. the DR-TEA IEEE Access 2026 paper | **MISSING** | No file in the repository. Verified novelty points the letter can use (all traceable): (a) DR-TEA evaluates omission-aware commitment accounting; this paper formalises **semantic interoperability assurance** with three equivalence layers (business / canonical-input / commitment-input); (b) it identifies **silent canonicalization drift** as a distinct threat family and separates it from parser non-conformance (RFC 8785 conformance is necessary, not sufficient); (c) it introduces **profile-bound commitments** (`pid_sem`/`pid_prov`) and a **specification-level oracle** with fail-closed handling; (d) it reports an independent **330-case blind holdout** (0/150 equivalence failures, 0/150 unsafe collapses, 30/30 fail-closed) and a **fair ablation** isolating each assurance property; (e) it documents a **spec-to-artifact divergence** (CR-0006: campaign formula 0/30 vs artifact Eq. 6 30/30) as a reproducibility case study. The letter itself should be authored/reviewed by the Lead. |
| 5 | Suggested reviewers (3–5) | **MISSING** | Not in the repository. This agent will **not** invent reviewer names or addresses — that would fabricate third-party personal data. The authors must supply the names, affiliations and e-mails. |
| 6 | Conflict-of-interest statement | **MISSING** | `grep` for `conflict`/`competing`/`interest` finds nothing. Only the grant footnote and the AI note exist. Add an explicit declaration (the authors are the only ones who can make it). |

## Pre-submission fixes carried over from G3 (from `docs/G3_AUDIT.md`)

- **`ieeeaccess.cls`** — required before any PDF-level check (item 1).
- **`rem:a0-injective` is never `\ref`'d** — add `Remark~\ref{rem:a0-injective}` in the RQ3 paragraph if the
  text should point at it.
- **Three bibitems are never cited** — `artifact`, `rfc7493`, `rfc8259`: cite them (JSON/I-JSON discussion,
  reproducibility section) or delete them.
- **Self-citation names** — `M. T. Le`, `D. T. Pham`, `H. G. Nguyen` appear in the `drtea`, `b2` and
  `artifact` entries. Standard third-person citation, but the `artifact` entry names the authors of this
  campaign's artifact; confirm the IEEE Access double-blind policy.
