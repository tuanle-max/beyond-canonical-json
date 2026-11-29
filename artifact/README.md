# Reproducibility artifact (self-contained tree)

This directory is the artifact itself: it can be zipped and attached to the submission, or
used as the basis of a public release. Nothing outside it is needed to verify the paper.

**Start here**

```bash
python scripts/verify_claims.py        # 13/13 checks, ~5 s, stdlib only
python scripts/reproduce.py --help     # manifest | verify-only | run-python | run-docker-go | archival | all
```

| Directory | Contents |
|---|---|
| `paper/` | manuscript and supplement, byte-exact (`58d95e97…`, `c69c6020…`) |
| `engines/python`, `engines/go` | the two independent implementations and their normative inputs |
| `corpora/` | every input the paper evaluates: E1 630, E2 31, E3 71, E3A 21, 18 batches, 5 membership controls, 10 KAT vectors, comparator 788 |
| `expected/` | the frozen outputs produced by the study, used as the comparison target |
| `results/tables/` | JSON behind Tables VI–X and all reconciliation reports |
| `results/phase_records/` | frozen P00–P02 planning, contract and KAT records, phase manifests, environment captures, SHA-256 lists |
| `evidence/` | archival evidence; `BCJ_V24_R2E_GATE05A_…zip` is required byte-exact by the closure verifier |
| `closure/` | commitment-closure checker and its pinned report |
| `scripts/` | reviewer entry points and the two archival verifiers |
| `docs/` | method, artifact map, limitations, provenance, sanitisation note |
| `MANIFEST.sha256` | SHA-256 of every file in this tree |

**Never edited:** anything under `paper/`. If a re-run disagrees with `expected/`, the
mismatch is a finding, not a reason to edit the shipped outputs — write to `reviewer_out/`
instead (all scripts default to that directory).

**Privacy note.** Every file here is free of personal paths and third-party e-mail addresses,
with one deliberate exception: `evidence/BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip` is
shipped byte-exact because it is the input to the commitment-closure check (C13) and to the
archival comparators. It still contains 37 occurrences of the author's local directory path
across 28 members (three compiled `.pyc` blobs among them) and contains no e-mail address of any
kind. Nothing else in the tree carries a personal path. See `docs/LIMITATIONS.md` §8 and
`docs/SANITIZATION_NOTE.md`.

Licensing: code MIT (`LICENSE`), data/evidence/documentation CC BY 4.0 (`LICENSE-DATA`).
