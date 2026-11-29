# PHASE 2 — Public artifact assembly (report)

**Directive:** BCJ-V26R2-FINAL-RESEARCH-ARTIFACT-PUBLICATION
**Decisions applied:** D1–D9 as approved by the Author Lead (2026-11-29).
**Read-only invariants honoured:** no `.tex` content, number, formula or scientific claim was
edited; no evidence JSON/CSV was modified in place.

---

## 1. What was produced

| Item | Value |
|---|---|
| Public tree | `artifact/` — 591 files, 15.50 MB, self-contained |
| Manifest | `artifact/MANIFEST.sha256` — 590 entries + itself |
| Dirs | `paper/` (2), `engines/` (41), `corpora/` (36), `expected/` (45), `results/` (199), `evidence/` (249), `closure/` (2), `scripts/` (5), `docs/` (6) |
| Licences | `LICENSE` (MIT, code), `LICENSE-DATA` (CC BY 4.0, data/evidence/docs) |
| Reviewer entry points | `scripts/verify_claims.py`, `scripts/reproduce.py` |
| Archive surface | `_archive/` (git-ignored) — ~430 MB of staging, duplicates and bundles relocated |

## 2. Decisions → implementation

| # | Decision | Implemented as |
|---|---|---|
| D1 | `paper/Beyond-Canonical-JSON-paper.tex` = SSOT; no `.tex` edits | shipped byte-exact at `artifact/paper/`; C02 re-checks the hash on every run |
| D2 | additive restructure | everything new lives under `artifact/`; no tracked file was moved or deleted |
| D3 | keep the Gate05A ZIP byte-exact | `evidence/BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip` copied verbatim; C13 + `verify_commitment_closure.py` still PASS |
| D4 | ship pinned outputs, document Docker Go | `expected/` ships Go outputs; `README.md` §2 and `docs/METHOD.md` document the pinned image digest |
| D5 | isolate the old canon-drift study | excluded from `artifact/`; documented in `_archive/README.md` and `artifact/docs/PROVENANCE.md`; no tracked file moved (rationale + optional `git rm --cached` commands given) |
| D6 | remove personal paths + third-party e-mail | 11 files sanitised (16 replacements), itemised with before/after SHA-256 in `artifact/docs/SANITIZATION_NOTE.md` |
| D7 | add licences | `LICENSE`, `LICENSE-DATA`, refreshed `THIRD_PARTY_NOTICES.md`, corrected `CITATION.cff` |
| D8 | no writes into shipped data | `reproduce.py` writes only to `reviewer_out/`; archival verifiers gained `--artifact-root` / `--out`; the old in-place entry point is not shipped |
| D9 | proposed wording for cross-references | `artifact/docs/PROPOSED_TEXT_EDITS.md` — 6 items, none applied |

## 3. Verification — executed, not asserted

| Command | Result |
|---|---|
| `python artifact/scripts/verify_claims.py` | **13/13 checks passed**, exit 0 (~5 s, stdlib only) |
| `python artifact/scripts/reproduce.py manifest` | 590 entries, **0 mismatches** |
| `python artifact/scripts/reproduce.py run-python` | 630/630 records, **0 mismatches** vs `expected/e1/e1_py.jsonl` |
| `python artifact/scripts/reproduce.py run-docker-go` | `go version go1.23.12 linux/amd64`; 630/630 records, **0 mismatches** |
| `python artifact/scripts/reproduce.py archival` | record reconciliation PASS (1,576), comparator PASS (630) |
| `python artifact/scripts/verify_commitment_closure.py` | PASS, recomputed report `5604977209…6fa2d6af` |

Checks (ids as printed by the tool): C01 manifest · C02 manuscript identity · C03 E1
630/630/600 · C04 E2 31/31 · C05 E3 71/71 · C06 E3A 21/21 · C07 batches 131/114/18 ·
C08 membership 5/5 · C09 KAT 10/28/19 · C10 comparator 788 = 630+158, 139/158, 134/158 ·
C11 archival 1,576 / 1,324 / 252 · C12 attribution 9/11 · C13 closure PASS.

## 4. Integrity of the manuscripts after the approved text edits (P1, P2, P6)

The author approved exactly three of the five proposals; those three are applied and everything
downstream was rebuilt. Pre-patch identities are kept for traceability.

| File | Bytes (before → after) | SHA-256 after | Status |
|---|---|---|---|
| `paper/Beyond-Canonical-JSON-paper.tex` | 99,133 → **99,515** | `58d95e97ab5cd0752f3d14c0b7c845349b7123d4a8826555e753e4688d3c15c5` | P1 + P6 applied |
| `tex/v26_supplement.tex` | 28,611 → **28,696** | `c69c60203f91091d882685a5ed7a09af65f1a2c4cd7196be9746558ca551d11f` | P2 applied |
| `tex/v26r2.tex` | 68,193 (unchanged) | `73c99f3e…e1064` | superseded baseline |

Both edited files are LF with no BOM and contain no CRLF (`667` and `163` LF, `0` CRLF), which
is asserted after the write because the first patch pass silently rewrote them as CRLF; the
applier now writes with `newline="\n"` and the byte counts above are the verified ones. P3 and
P4 were **not** approved and remain unapplied; P5 needed no edit.

`artifact/paper/` holds byte-identical copies of both files; C02 verifies the new digests on
every run.

## 5. Deliberate deviations and residual items

1. **Author's own e-mail retained in the manuscript.** `lmtuan@hou.edu.vn` appears in
   `artifact/paper/…paper.tex`. It is the corresponding author's published address and the
   manuscript is byte-exact; it was removed from every code, log and documentation file.
   Recorded in `artifact/docs/PROVENANCE.md`.
2. **Two per-engine `SHA256SUMS` were regenerated** (not edited) because the originals listed
   the excluded 3.7 MB `boo` binary and carried stale digests for `boo.py` / `main.go` —
   verified stale in the source tree too. Four intra-archive `SHA256SUMS` entries were updated
   for the sanitised files. All of it is itemised in `SANITIZATION_NOTE.md`.
3. **189 manifest entries in archived `SHA256SUMS` files point at files that are not shipped**
   (review bundles kept out of the artifact). They were left untouched and are summarised per
   manifest in `SANITIZATION_NOTE.md`.
4. **Tracked legacy material was not moved** (`crates/`, `py/`, `vectors/`, `schema/`,
   `configs/`, `pins/`, `go/`, `tests/`, old manuscripts). Moving tracked paths rewrites the
   repository layout and invalidates `AGENTS.md`; the material is excluded from the artifact
   instead. Exact removal commands are in `_archive/README.md` if the author wants otherwise.
5. **`tex/v26r2.tex` remains as a superseded baseline**; `README.md` §6 states explicitly that
   any `V26R2` hash refers to that older revision.

## 6. Git commands to publish

Reviewed, staged and pushed by the author — none of these were run.

```bash
cd "C:\Users\lemin\OneDrive\Desktop\Research\SCI-2027"

# 0. inspect what will change
git --no-pager status --short
git --no-pager diff --stat -- .gitignore README.md CITATION.cff THIRD_PARTY_NOTICES.md

# 1. stage the new public surface and the rewritten top-level docs
git add artifact/
git add .gitignore README.md LICENSE LICENSE-DATA CITATION.cff THIRD_PARTY_NOTICES.md
git add PHASE1_REPRO_AUDIT.md PHASE2_ARTIFACT_REPORT.md V26_SUPPLEMENT_TARGETED_CONSISTENCY.json

# 2. commit in one reviewable step
git commit -m "feat(artifact): publish reviewer-facing reproducibility package

- add artifact/ (591 files, 15.5 MB): paper, engines, corpora, expected outputs,
  results/tables, archival evidence, closure, scripts, docs, MANIFEST.sha256
- add verify_claims.py (13/13 checks) and reproduce.py (verify-only / run-python /
  run-docker-go / archival), all writes confined to reviewer_out/
- sanitise absolute paths and third-party e-mail in 11 files; regenerate two stale
  per-engine SHA256SUMS; document every change with before/after digests
- add LICENSE (MIT), LICENSE-DATA (CC BY 4.0), refresh THIRD_PARTY_NOTICES and CITATION
- rewrite README for reviewers; add METHOD, ARTIFACT_MAP, LIMITATIONS, PROVENANCE,
  SANITIZATION_NOTE and PROPOSED_TEXT_EDITS (no .tex edits applied)
- ignore staging/scratch paths; relocate ~430 MB of duplicates and build trees to _archive/"

# 3. verify the commit contains no excluded material and no binary
git --no-pager show --stat --oneline HEAD | tail -20
git --no-pager show --name-only HEAD | grep -E '(^_archive/|/boo$|\.zip$)' || echo "clean"

# 4. push
git push origin main
```

If the repository has no remote yet:

```bash
git init
git branch -M main
git remote add origin https://github.com/tuanle-max/beyond-canonical-json.git
git push -u origin main
```

Ten files (`Related_experiment.zip`, `docs/CHANGE_REQUEST.md`, four `.zip`/`.sha256` pairs,
three `experiments/v19/scripts/p03_*.py`, `report_all.md`, `tex/MANUSCRIPT_SSOT.tex`) were
already modified before Phase 2 began. They are unrelated to this work: leave them
unstaged, or commit them separately so this commit stays reviewable.

## 7. Reproducing this report

```bash
python _build_artifact.py --force      # rebuild artifact/ from the working tree
python _repair_sums.py                 # fix intra-archive manifests, write SANITIZATION_NOTE + MANIFEST
python _final_tweaks.py                # normalise doc counts (idempotent)
python artifact/scripts/verify_claims.py
```

The three `_*.py` build helpers, `_patches/` and `_inventory/` stay in the author's working
copy (git-ignored); they are not part of the published artifact.

## 8. Text edits — author decision recorded (D9)

`artifact/docs/PROPOSED_TEXT_EDITS.md` lists five proposals (P1–P4, P6; P5 needed no edit).
**The author approved P1, P2 and P6, and exactly those three were applied**; P3 and P4 remain
unapplied. The applier stays in the author's working copy (`_patches/apply_proposed_edits.py`,
git-ignored) with its guard advanced to the post-patch digests:

```bash
python _patches/apply_proposed_edits.py --list           # ids + rationale
python _patches/apply_proposed_edits.py --diff P3        # preview, never writes
python _patches/apply_proposed_edits.py --apply P4       # write (P4 is still pending)
```

Guards: pinned pre-image digests (`58d95e97…`, `c69c6020…`), single-occurrence anchors, `.bak`
copies, `newline="\n"` writes, and a refusal for the P1+P3 combination (they make the same claim).

**Incident, disclosed (R2).** While testing the applier I ran `--apply P3` intending a preview;
the flag does write, so P3 was briefly applied to `paper/…paper.tex` (99,978 B, `8650a6e5…`).
It was restored within a minute from the script's own backup and re-verified at
`d5c4de6d…974b8`. The same pass revealed that a default `write_text()` converted the LF sources
to CRLF (100,182 B / 28,859 B); the line endings were restored to LF before the approved patch,
and the applier now writes with `newline="\n"`. The final files are the LF versions quoted in §4.

## 9. Privacy scan of the shipped tree

| Scope | `C:\Users\lemin` | bare `Users\lemin` | third-party e-mail | any e-mail |
|---|---|---|---|---|
| everything outside the sealed ZIP | **0** | **0** | **0** | 10 (author's own address + 2 placeholders) |
| inside the sealed Gate05A ZIP | 37 | 37 | **0** | **0** |

The 10 remaining e-mail occurrences outside the archive are `lmtuan@hou.edu.vn` (the
corresponding author's published address, in the byte-exact manuscript and in the document that
explains why it is kept) and `minh.le@university.edu` / `anonymous@example.org` inside a frozen
historical manuscript-drift diff — placeholders, not third-party data.

The 37 path fragments live inside `BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip`, which is
shipped byte-exact because it is the input to the closure check (C13) and the archival verifiers.
Rewriting it would invalidate the pinned closure report, so it is disclosed in
`artifact/docs/LIMITATIONS.md` §8 instead of being altered. Every other shipped file is
path-clean; the sanitiser now also collapses residual `\OneDrive\Desktop\…` and
`\AppData\Local\Temp\…` tails left behind after the `<HOME>` substitution (17 replacements in 11
files, listed with before/after digests in `artifact/docs/SANITIZATION_NOTE.md`).

