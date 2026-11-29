# Method: how to verify this artifact, and what each step actually proves

Three increasing levels of effort. Pick the one that matches your review budget.

## Level 0 — 5 seconds, no dependencies

```bash
python scripts/verify_claims.py --quick
```

Recomputes 11 of the 13 checks from shipped files only (skips the archival ZIP checks).
Proves: the corpora have the sizes the paper claims, both backends agree on every record,
the batch/KAT/membership structures are exactly as reported, the derived tables match.

## Level 1 — 30 seconds, no dependencies

```bash
python scripts/verify_claims.py
```

Adds the two archive-based checks:

- **C11** opens `evidence/BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip`, walks the
  seven Python-path and seven Go-path record files inside it, and re-derives 1,576 total
  observations, 1,324 admitted, 252 non-admitted, and re-verifies all 1,324 canonical-byte
  digests and 1,324 leaf digests by recomputing SHA-256 over the stored preimages.
- **C13** runs `closure/BCJ_commitment_closure.py` (SHA pinned in the verifier) against the
  same archive and requires the recomputed report to equal `closure/BCJ_commitment_closure.json`
  byte-for-byte.

## Level 2 — 1–3 minutes, needs Python (Docker optional)

```bash
python scripts/reproduce.py run-python     # re-executes the 630-record corpus
python scripts/reproduce.py run-docker-go  # re-executes it on the Go engine, pinned image
python scripts/reproduce.py archival       # re-derives the reconciliations
```

`run-python` and `run-docker-go` are **fresh executions**, not replays of shipped files: the
engine binary is invoked on `corpora/e1/e1_records.jsonl` and the output is compared
field-by-field against `expected/e1/`. Any divergence is printed with the record id.

## What is NOT reproducible, and why that is stated rather than hidden

| Paper element | Reproducible here? | Reason |
|---|---|---|
| E1–E3A agreement, canonical bytes | yes, re-executed | engine + corpus shipped |
| Batch reconstruction, KAT, membership | yes | fixtures + expected outputs shipped |
| Comparator (630 + 158) | counts yes; the comparator binary is shipped (`corpora/comparator/conv_engine.py`) but its 788 raw decisions are archival | comparator runs under a different dependency set (`requirements.lock`) |
| Guard ablation (P04), authorization ablation (P05) | **no** — archival recomputation only | run under a shared Python orchestration over both backends; the paper reports them as historical evidence |
| Stage attribution | archival | python-only, 11 perturbations, reported as descriptive |

The distinction is the paper's own: Table `tab:classes` (IV) separates evidence classes, and
§Normative Reconciliation and Corrective Scope states which results are historical.

## Ordering, if you want to run everything from a clean shell

1. `manifest` — establish that the tree is intact before interpreting anything.
2. `verify-only` — recompute the paper's numbers.
3. `run-python`, `run-docker-go` — re-execute the primary corpus.
4. `archival` — re-derive the reconciliation counts from the archive.
5. `verify-only` again — confirm nothing you ran changed the shipped state (it cannot: all
   writes go to `reviewer_out/`).

## Failure modes you may hit

| Symptom | Cause | Action |
|---|---|---|
| C03 fails with canonical-byte mismatches only | Python ≥ 3.13 Unicode database differs from UCD 15.0.0 | re-run on 3.12.9 |
| `run-docker-go` fails to pull | network-restricted host | use `verify-only`; the pinned Go output is shipped |
| `sha256sum -c SHA256SUMS` fails inside `engines/go` | you are using the presanitisation manifest from the study, not the regenerated one | use `MANIFEST.sha256` at the artifact root, which is authoritative; the shipped `engines/*/SHA256SUMS` were regenerated to match the published bytes |
| `verify_claims.py` reports a MANIFEST mismatch | the tree was edited after publication | restore from the release archive |
