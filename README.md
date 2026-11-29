# Beyond Canonical JSON — reproducibility artifact

Companion repository for the manuscript **"Beyond Canonical JSON"** (IEEE Access).
It contains the two independent implementations evaluated in the paper, every corpus they
were run on, the frozen outputs they produced, the derived tables behind the paper's
tables, and the archival evidence used for the reconciliation counts.

The point of this repository is narrow and deliberate: **a reviewer should be able to
confirm every number in the paper from files in this repository, without installing
anything and without having to trust the authors.**

---

## 1. Sixty-second check (no Docker, no packages, no writes)

```bash
cd artifact
python scripts/verify_claims.py
```

Expected: `13/13 checks passed`, exit code 0. Runtime ≈ 5 s. Requires Python 3.10+ and
nothing else — the script uses only the standard library.

What it recomputes, from the shipped files only:

| # | Check | Paper object | Result reported |
|---|---|---|---|
| C01 | every shipped file matches `MANIFEST.sha256` | — | 590 entries, 0 mismatches |
| C02 | manuscript + supplement are byte-exact | §I–§X | `58d95e97…` / `c69c6020…` |
| C03 | E1 equivalence corpus: admission, reason, canonical bytes | Table `tab:regression` (VI) | 630/630, 630/630, 600/600 |
| C04 | E2 boundary suite, both backends + oracle | Table `tab:regression` (VI) | 31/31 |
| C05 | E3 adversarial suite | Table `tab:regression` (VI) | 71/71 |
| C06 | E3A corrective-boundary suite | Table `tab:regression` (VI) | 21/21 |
| C07 | batch reconstruction: leaves, internal nodes, roots | Table `tab:batch` (VII) | 18 batches, 131/114/18 per path |
| C08 | membership controls, both backends | §RQ3 Incremental Execution Assurance | 5 fixtures, 5/5 agree |
| C09 | keyed-answer tests (KAT) | §Authenticated Reference Assurance | 10 vectors, 28 leaves, 19 nodes, 10/10 roots |
| C10 | conventional comparator | Table `tab:claims` (XII), §Comparison | 788 = 630 + 158; 139/158, 134/158 |
| C11 | archival record reconciliation | §RQ2 Frozen-Corpus Regression Conformance | 1,576 obs; 1,324 admitted; 252 non-admitted |
| C12 | stage attribution | §Stage Attribution | 9/11 perturbations matched |
| C13 | commitment closure | §Versioned Semantic Contract | PASS |

Add `--json report.json` for a machine-readable copy, `--quick` to skip C11 and C13
(the two checks that open the 4 MB archive).

---

## 2. Reproducing more than the counts

```bash
cd artifact

# verify the shipped tree, do not modify it
python scripts/reproduce.py manifest

# re-run the Python engine on the 630-occurrence corpus (≈2 s)
python scripts/reproduce.py run-python

# re-run the Go engine inside the pinned toolchain image (needs Docker)
python scripts/reproduce.py run-docker-go

# re-derive the archival reconciliations from the archived evidence
python scripts/reproduce.py archival

# everything above, in dependency order
python scripts/reproduce.py all
```

All generated files go to `artifact/reviewer_out/`. **No command in this repository
writes into the shipped data** — the historical entry point used to overwrite its own
evidence, which is why it was replaced.

Verified on the publish date of this artifact:

| Leg | Command | Outcome |
|---|---|---|
| Python 3.12.9 | `reproduce.py run-python` | 630/630 records, **0 mismatches** vs `expected/e1/e1_py.jsonl` |
| Go 1.23.12 linux/amd64 (Docker) | `reproduce.py run-docker-go` | 630/630 records, **0 mismatches** vs `expected/e1/e1_go.jsonl` |
| archival | `reproduce.py archival` | record reconciliation PASS (1,576), comparator PASS (630) |
| claims | `verify_claims.py` | 13/13 PASS |

```bash
# the pinned Go image (digest, not a tag — do not substitute a local toolchain)
docker pull golang@sha256:167053a2bb901972bf2c1611f8f52c44d5fe7e762e5cab213708d82c421614db
docker run --rm golang@sha256:167053a2bb901972bf2c1611f8f52c44d5fe7e762e5cab213708d82c421614db \
    /usr/local/go/bin/go version     # -> go version go1.23.12 linux/amd64
```

If Docker is unavailable, the Go leg is still checkable: the pinned Go outputs are shipped
in `artifact/expected/`, and C03 in `verify_claims.py` compares the two backends'
adjudication of all 630 records against each other.

---

## 3. What is where

```
artifact/
├── paper/            manuscript + supplement, byte-exact, never edited
├── engines/          python/ and go/ implementations, plus the normative inputs
│                     (contract, field semantics, error taxonomy, manifests, locks)
├── corpora/          e1/ e2/ e3/ e3a/ e4_batches/ membership/ kat/ comparator/
├── expected/         the frozen outputs reviewers compare against
├── results/
│   ├── tables/       the JSON behind Tables VI–X and the reconciliation reports
│   └── phase_records/  frozen P00–P02 records (planning, contract, KAT)
├── evidence/         archival evidence, incl. the Gate05A review archive (byte-exact)
├── closure/          commitment-closure checker + its pinned report
├── scripts/          verify_claims.py, reproduce.py, archival verifiers
├── docs/             METHOD, ARTIFACT_MAP, LIMITATIONS, PROVENANCE, SANITIZATION_NOTE
└── MANIFEST.sha256   SHA-256 of every shipped file
```

`artifact/docs/ARTIFACT_MAP.md` maps each paper section and table to the exact files that
support it, including the ones that only have archival support.

---

## 4. Environment the numbers were produced in

| Component | Pinned value | Where it matters |
|---|---|---|
| Python | **3.12.9** | `unicodedata.unidata_version == 15.0.0`; Python 3.13 ships a newer Unicode database and can change NFC results |
| `rfc8785` | **0.1.3** | reference JCS serializer used by the Python engine |
| Go | **1.23.12 linux/amd64** | reached through the pinned image digest above; a newer host toolchain is not equivalent |
| `golang.org/x/text` | v0.19.0 | Unicode normalization in the Go engine |
| `github.com/gowebpki/jcs` | v1.0.1 | JCS in the Go engine |
| Docker (optional) | any recent version | only needed for `run-docker-go` |

The Python engine needs only the standard library plus `rfc8785` for the canonical-bytes
comparison path; the shipped corpus adjudication runs on a bare interpreter.

Check your interpreter before trusting a re-run:

```bash
python -c "import sys, unicodedata; print(sys.version.split()[0], unicodedata.unidata_version)"
# 3.12.9 15.0.0
```

---

## 5. What this artifact does — and does not — establish

Read this before concluding that something is missing.

1. **Two evidence classes are shipped.** Re-executable evidence (E1–E3A, batches,
   membership, KAT, Go/Python backends) and *archival* evidence (the guard and authorization
   ablations, P04/P05). Only the first class is re-executed by `reproduce.py`; the second is
   *re-derived* from the archived records by `reproduce.py archival`.
2. **The guard (P04) and authorization (P05) ablations are not re-runnable by design.** They
   ran under a shared Python orchestration over two backends, and the paper reports them as
   historical evidence after the corrective repair. Their numbers (45/75/55/85 correct,
   55/25/45/15 unsafe, 15/40 → 40/40, 236/236 reconciliation) come from
   `results/tables/*` and are verified as *archival recomputation*, not as fresh execution.
   The paper states this explicitly; so does `docs/LIMITATIONS.md`.
3. **Stage attribution is a small, python-only experiment** (11 perturbations, 9 matched,
   2 mismatched, 1 unresolved). It is descriptive, not a population estimate.
4. **No seed is involved at review time.** The corpora are frozen input files, not generated
   samples. There is no `--seed` flag because there is nothing to seed. Seeds appear only in
   a superseded study that is not part of this artifact.
5. **Agreement is not accuracy.** Cross-implementation agreement bounds common-mode risk
   only; it does not establish universal semantic correctness, and the comparator result
   (630/630 and 600/600 agreement) is deliberately *not* presented as a superiority claim.
6. **No clean-room reproduction and no third-party replication** were performed. The paper
   says so; this repository cannot manufacture that evidence either.
7. **The sealed Gate05A archive is shipped byte-exact, so it still contains local path
   strings.** `evidence/BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip` (790 members,
   4.07 MB) is the input to the commitment-closure check (C13) and to the archival comparators;
   rewriting its bytes would invalidate the pinned closure report. It therefore still contains
   37 occurrences of the author's local directory path across 28 members (three of them compiled
   `.pyc` blobs), and it contains no e-mail address of any kind. Every file outside that archive
   is path-clean; see `docs/LIMITATIONS.md` §8 and `docs/SANITIZATION_NOTE.md`.

---

## 6. Manuscript identity

| File | Bytes | SHA-256 | Role |
|---|---|---|---|
| `artifact/paper/Beyond-Canonical-JSON-paper.tex` | 99,515 | `58d95e97ab5cd0752f3d14c0b7c845349b7123d4a8826555e753e4688d3c15c5` | **SSOT** for this artifact |
| `artifact/paper/v26_supplement.tex` | 28,696 | `c69c60203f91091d882685a5ed7a09af65f1a2c4cd7196be9746558ca551d11f` | supplementary material |

Working copies of both files live at `paper/` and `tex/v26_supplement.tex` in the repository
root; the artifact copies are byte-identical and were not edited during assembly (C02 checks
this on every run).

`tex/v26r2.tex` (68,193 B) is an **earlier, superseded** revision of the same manuscript.
It is retained for provenance only. Any document that cites a `V26R2` hash is describing that
older revision, not this artifact.

---

## 7. Licensing

- **Code** — MIT, see [`LICENSE`](LICENSE).
- **Data, evidence, documentation, LaTeX** — CC BY 4.0, see [`LICENSE-DATA`](LICENSE-DATA).
- **Third-party components** keep their own terms, see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

---

## 8. How this tree was assembled (and what was removed)

- Every shipped file is listed with its SHA-256 in `artifact/MANIFEST.sha256` (590 entries).
- Eleven files had the author's absolute Windows paths and two e-mail addresses replaced;
  the replacements are non-semantic and are itemised, with before/after hashes, in
  `artifact/docs/SANITIZATION_NOTE.md`. Four intra-archive `SHA256SUMS` files were updated
  accordingly, and the two per-engine manifests were regenerated because the originals
  listed an excluded 3.7 MB binary and carried stale digests.
- Staging trees, four byte-identical copies of the experiment tree, and ~430 MB of review
  bundles were moved out of the published surface; superseded manuscripts and the earlier
  canon-drift study are retained in git history but are not part of the artifact.

`artifact/docs/PROVENANCE.md` records what was deliberately excluded and why.

---

## 9. Reporting a problem

If a check fails on your machine, please include the output of

```bash
cd artifact && python scripts/verify_claims.py --json /tmp/report.json && cat /tmp/report.json
```

and your `python -c "import sys, unicodedata; print(sys.version, unicodedata.unidata_version)"`.
A mismatch that only appears on Python ≥ 3.13 is almost always the Unicode database, not the
implementation.

