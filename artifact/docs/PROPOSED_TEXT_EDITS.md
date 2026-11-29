# Proposed wording for the manuscript and supplement

**Status — author approved P1, P2 and P6; those three are applied.** The manuscript is now
99,515 B / `58d95e97…`, the supplement 28,696 B / `c69c6020…`, both LF with no BOM; the
pre-patch identities were 99,133 B / `d5c4de6d…` and 28,611 B / `0d067634…`. P3 and P4 were
**declined** by the author (P1 + P2 + P6 already carry the cross-reference thread, and a fourth
sentence would repeat the point or clutter the supplement draft), so they are not applied; P5
required no edit. The text below is kept as the record of what changed and what did not.

---

## P1 — the manuscript never points to the supplementary material

**Observed.** The SSOT manuscript uses "supplementary" only as an adjective for the
supplementary boundary corpus (2 occurrences). It contains **no** reference to the
Supplementary Material document. The superseded V26R2 revision contained 5 such references;
the selected supplement contains none either. A reviewer therefore has no route from the
paper to the supplement.

**Proposed text.** Append one sentence to the `Data Availability` section:

```latex
The supplementary material contains the frozen corpora, the two implementations, the
expected outputs, the per-table reconciliation reports, and a verification script that
recomputes every count reported here.
```

**Why it is safe.** It asserts only what the artifact now contains; it introduces no new
claim, number, or comparison.

---

## P2 — the supplement does not point back to the manuscript

**Observed.** `tex/v26_supplement.tex` refers to "the paper" in prose but never to a specific
section, table or equation of the main text.

**Proposed text.** At the end of the first paragraph of the supplement:

```latex
Section, table and equation numbers in this supplement refer to the main manuscript.
```

**Why it is safe.** Purely navigational.

---

## P3 — optional: name the checkable object in the availability statement

**Observed.** The `Data Availability` section states where the artifact lives but not what a
reader can do with it. A reviewer who wants to confirm one number currently has to read the
repository README.

**Proposed text (one sentence, optional):**

```latex
The accompanying verification script re-derives all counts reported in
Tables~\ref{tab:regression}--\ref{tab:trust} from the shipped files without executing either
implementation.
```

**Why it is safe.** It is true today (`scripts/verify_claims.py` recomputes all of those
counts), and it makes the strongest reproducibility claim the artifact can actually support
without overstating it.

---

## P4 — terminology drift between the two documents (informational, no edit required)

| Manuscript | Supplement | Comment |
|---|---|---|
| "the five correctness obligations" (1 occurrence) | "the five prescribed listed-record NFC equalities" (1 occurrence) | same object; a reader comparing the two documents may hesitate |

**If you prefer to harmonise**, change the supplement phrase to
"the five correctness obligations (the five prescribed listed-record NFC equalities)".
Otherwise no action — I have recorded it in `SANITIZATION_NOTE`-adjacent docs as a
terminology difference, not a conflict.

---

## P5 — presentation of the guard-ablation ratios (informational, no edit required)

**Observed.** The manuscript writes `45/100` and `85/100`; the supplement states the same
quantities as table cells (`A1 &45&55&40&34&6&39--45`, `A2&85&15&40&34&6&79--85`). No value
conflicts; only the notation differs.

**No edit proposed.** `verify_claims.py` cross-checks the values regardless of notation.

---

## P6 — optional: one sentence separating re-executable from archival evidence

**Observed.** The manuscript states which results are historical, but that statement sits in
§Normative Reconciliation and Corrective Scope; a reviewer who starts at §Results may look for
a re-run of the guard ablation and not find one.

**Proposed text.** One sentence at the start of the guard-ablation description:

```latex
The guard ablation is reported as archived evidence: its measurement is reconciled from the
retained execution records rather than re-executed in the reproduction package.
```

**Why it is safe.** It restates what the paper already says elsewhere and what
`docs/LIMITATIONS.md` documents on the artifact side.

---

## Summary for approval

| # | Where | Edit type | Risk |
|---|---|---|---|
| P1 | `\section*{Data Availability}` | +1 sentence | none (descriptive) |
| P2 | supplement, first paragraph | +1 sentence | none (navigational) |
| P3 | `\section*{Data Availability}` | +1 sentence (optional) | none, but only true with the current artifact |
| P4 | supplement | optional term harmonisation | none |
| P5 | — | no edit | — |
| P6 | guard-ablation description | +1 sentence (optional) | none (already stated elsewhere) |

**P1 and P3 are alternatives, not additive.** P1 already states that a verification script
recomputes every count; P3 states the same thing with table references. Applying both would
repeat the claim in one paragraph, so the patch tool refuses that combination.

## How the patches are prepared (nothing applied yet)

A ready-to-run applier lives outside the artifact, in the author's working copy
(`_patches/apply_proposed_edits.py`, git-ignored):

```bash
python _patches/apply_proposed_edits.py --list          # item ids and one-line rationale
python _patches/apply_proposed_edits.py                 # dry run: print every diff, write nothing
python _patches/apply_proposed_edits.py --diff P3       # preview specific items, still writes nothing
python _patches/apply_proposed_edits.py --apply P1 P2   # apply exactly those items
```

It refuses to run unless the target file still starts with the pinned digest
(the pre-image guard was advanced to `58d95e97…` / `c69c6020…` after P1, P2 and P6 were
applied), aborts if any anchor matches more than once, keeps a `.bak` copy under
`_patches/backups/`, and never touches the artifact tree or the recorded hashes. After
applying, rebuild and re-verify:

```bash
python _build_artifact.py --force && python _repair_sums.py && python _final_tweaks.py
python artifact/scripts/verify_claims.py
```

All three files are LF with no BOM and match the digests recorded in the repository README §6
(`58d95e97…` manuscript, `c69c6020…` supplement, `73c99f3e…` superseded v26r2).
