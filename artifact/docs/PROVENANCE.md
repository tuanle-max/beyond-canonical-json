# Provenance

## What this artifact is a copy of

Every file under `engines/`, `corpora/`, `expected/`, `results/`, `evidence/` and `closure/`
is a copy of a file produced during the study, taken from the working tree that also holds the
manuscript. The copy operation is scripted and auditable: `_build_artifact.py` (in the
repository root, not shipped) records, for every file, its source path, byte size, published
SHA-256, and whether its bytes changed during sanitisation. The per-file record is kept in
`_inventory/artifact_build.json` in the author's working copy.

The only transformations applied were:

1. removal of `__pycache__`, `.pytest_cache` and the 3.7 MB compiled `boo` binary;
2. replacement of the author's absolute Windows paths and two e-mail addresses in 11 files
   (itemised in `SANITIZATION_NOTE.md`), plus regeneration of the two per-engine
   `SHA256SUMS` files and update of four intra-archive `SHA256SUMS` entries that covered the
   changed files.

No count, digest, field name, decision or corpus record was altered.

One personal e-mail address (`lmtuan@hou.edu.vn`) remains in
`paper/Beyond-Canonical-JSON-paper.tex`. This is intentional: it is the corresponding
author's affiliation address in the published manuscript, and the manuscript is shipped
byte-exact. It was removed from every code, log and documentation file.

## Manuscript lineage

| Revision | Bytes | Status |
|---|---|---|
| `paper/Beyond-Canonical-JSON-paper.tex` | 99,515 | **SSOT** — the version this artifact supports (post-approval: P1 + P6 applied; was 99,133 B / `d5c4de6d…`) |
| `tex/v26r2.tex` | 68,193 | superseded revision (editorial-only delta vs its recovered original; 0 material scientific contradictions) |
| `v26_supplement_submit.tex` | 75,155 | legacy V25-derived supplement, CRLF, **not** the selected supplement |
| `tex/v26_supplement.tex` | 28,696 | **selected** supplement, byte-identical copy shipped in `paper/` (post-approval: P2 applied; was 28,611 B / `0d067634…`) |

The V26R2 provenance records produced earlier in the project
(`FINAL_BASELINE_RESOLUTION.json`, `SOURCE_IDENTITY_RESOLUTION.json`,
`V26R2_SCIENTIFIC_INVARIANCE_REPORT.json`) describe the *v26r2* baseline. They remain valid
for that revision and are not restated for the SSOT here; the SSOT identity is asserted
directly by check C02 of `verify_claims.py`.

## Superseded study (deliberately excluded)

The repository also contains the working tree of an earlier, different study
("Same Event, Two Roots", Springer LNNS): `crates/`, `py/canon/`, `scripts/canonlint.py`,
`vectors/golden_v1.json`, `schema/{k12_core,e9_extended}.json`, `configs/profile_v*.yaml`,
`pins/`, `go/`, `tests/`, `docs/EXPERIMENT_PROTOCOL.md`, `report_all.md`, `REPLAY_*.csv`,
`J01_*`, `J02_*`, `EVIDENCE_BUNDLE_G1_R2/`.

It uses a different schema (v1.1), different mutators (M1–M10), different metrics
(SDR/UCR) and a seeded generative procedure (root seed 42). **None of it is referenced by the
manuscript or by this artifact.** It is excluded because including it would let a reader
mistake pre-registered regeneration for the frozen-corpus protocol the paper actually uses.

## Review archives

Twenty-one internal review ZIPs sit in the repository tree. Only one is required:
`evidence/BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip`, whose SHA-256
(`c2d61234…47c8`) is pinned inside `scripts/verify_commitment_closure.py` and checked on every
run. The others are process artefacts and are excluded from the artifact.

## How to re-derive the exclusions

```bash
# what the artifact contains
cat artifact/MANIFEST.sha256 | wc -l

# what changed during assembly, with before/after digests
cat artifact/docs/SANITIZATION_NOTE.md
```
