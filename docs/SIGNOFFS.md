# SIGNOFFS — acceptance record (canon-drift)

This file records the Experiment Lead's acceptance decision per task. It is the only file where a
verdict is written; implementation agents execute the decision, they do not author it (AGENTS.md
ROLE / R1). `docs/FREEZE.md` remains the SSOT for artifact hashes and is not touched by agents.

## Acceptance log

| task | date | verdict | deliverable / evidence | notes |
|---|---|---|---|---|
| **P00.1** | 2026-11-05 | **PASS** | `TASK_REPORT.md`, `logs/env_versions.txt`, commit `9b0b174` | Skeleton + environment. A3 node sub-item was blocked (npm pin unresolvable) and escalated as CR-0001; resolved in P00.2. `tex/llncs.cls` (S3) supplied by the Lead after this task. |
| **P00.2** | 2026-11-05 | **PASS** | `TASK_REPORT_P00_2.md`, `pins/DIGESTS.json`, `runs/20261105T153607Z_P00.2-smoke/`, `runs/20261105T153621Z_P00.2-test/`, commits `7a77cf4…4c515a9` | B1–B8 all met. B2 is signed on the 15:36Z green run (20/20 byte-identical, digest `a7654a53…89985`); re-execution on the authoring host is blocked by Windows App Control and was accepted as an environmental limitation (decision **B**), with the clean re-run deferred to P00.5 on the Linux box. |
| **P00.3** | 2026-11-05 | **PASS** | `TASK_REPORT_P00_3.md`, `schema/k12_core.json`, `schema/e9_extended.json`, `py/canon/schema_validator.py`, `docs/SCHEMA_TRACE.md`, `derived/schema_validation_{k12,e9}.csv`, commits `5bf7aa6…18aa56a` | A1–A7 met: 10/16 properties, 100/100 synthetic records valid, negative control fails as expected, 0 orphan mutators, `make test` still 13 passed. Task first stopped at BƯỚC 1 (CR-0003: inputs absent from `docs/`; §VII-A/Table 14 carry no field list) and was executed under **decision B** with the Lead-supplied field list. Provenance caveat recorded (report §6): the paper/patent citations supplied with decision B could not be verified and were **not** quoted. |

Signed by: **Experiment Lead**, 2026-11-05.

## Decisions recorded at these sign-offs

1. **CR-0001 — Option A** (`docs/CHANGE_REQUEST.md`): the ES6 reference implementation of
   `github.com/cyberphone/json-canonicalization` is **vendored at a pinned git commit**
   (`32a48195b9b20fe67b1795e39e4509f14d860b45`), *not* installed from npm; `pins/package.json`
   drops the unresolvable dependency and becomes a private manifest pointing to
   `pins/js/PROVENANCE.md`; the Go side pins the same repository's module through the module proxy.
2. **CR-0002 — path corrections**: upstream file is `node-es6/canonicalize.js` (not
   `…/jsoncanonicalizer.js`) and the Go module is the repository root
   (`github.com/cyberphone/json-canonicalization`, import path `webpki.org/jsoncanonicalizer`,
   pseudo-version `v0.0.0-20261011152517-32a48195b9b2`).
3. **B2 caveat (decision B)**: the 15:36Z run stands as acceptance evidence; the Go leg re-run is
   deferred to P00.5 on Linux and must reproduce digest `a7654a53…89985`.
4. **Line endings**: `LF` is enforced repository-wide via `.gitattributes`
   (`* text=auto eol=lf`), with two documented exceptions — `runs/**` (recorded evidence whose
   sha256 is quoted in `runs/manifest.csv`, AGENTS.md R4) and binary artifacts (`*.whl` etc., whose
   filtered bytes would break `pins/DIGESTS.json`). Committed as
   `chore: enforce LF line endings via .gitattributes`.
5. **CR-0003 — decision B (P00.3)**: the `Downloads` copies are accepted as the source documents
   (non-canonical names), the **Lead-supplied field list** (10 K-12 + 6 domain) is the SSOT for the
   schemas, the 100-record validation fixture is **synthetic** (seed 42, labelled in-file), and
   `jsonschema>=4.20.0` is approved and pinned. The agent's refusal to transcribe citations it could
   not verify was reviewed and **approved** (R1 “execute, not design”; R2 “no fabrication”).
6. **Canonical field name**: `ingestion_auth_tag` is the campaign's field name — it supersedes the
   `ingestion_auth` spelling used inside the decision-B JSON snippet.
7. **E9 composition**: `schema/e9_extended.json` **inlines** the 16 properties instead of composing
   with `allOf: [{"$ref": "k12_core.json"}]`. Accepted — identical semantics, and the file is
   standalone-validatable (and literally carries 16 properties, as A2 requires).
8. **Append-only notes in earlier reports**: the one-line notes appended to `TASK_REPORT.md` and
   `TASK_REPORT_P00_2.md` are accepted (R4 append-only spirit / R9), because P00.3 changed files
   those reports hash; no signed value was altered and the old → new mapping lives in
   `TASK_REPORT_P00_3.md` §11.
9. **Provenance caveat (open, Lead action)**: the six domain field names and the claim-3 vocabulary
   are **Lead-authorised**, not paper/patent quotations. Before the manuscript pin wording is fixed,
   the Lead should supply the exact section (or a Lead-authored SSOT document) so the citation can be
   made truthfully.

## Still open (not part of these sign-offs)

| item | owner | state |
|---|---|---|
| `docs/FREEZE.md` — six hashes (`manuscript_tex_sha`, `protocol_sha`, `golden_v1_sha`, `corpus_sha`, `pins_digests_sha`, `ssot_commit_sha`) | Lead | all `pending`; frozen only at the P00 close-out signature |
| P00.5 — Go leg re-run on Linux, must match `a7654a53…89985` | agent, next phase | hooks in `TASK_REPORT_P00_2.md` §11 |
| Manuscript pin wording (CR-0001 closing line) | Lead | “amended at results-fill stage; agent must not edit tex/” |
| `schema/*` (P00.3) and `vectors/golden_v1.json` (P00.4) | next tasks | `schema/*` delivered and signed in P00.3; `vectors/` still untouched (seal `b48aff93…`) |
| **P00.4 input** — `docs/drtrea_mainnet_manifest.json` (30 batch commitments) | **Lead** | **NOT PRESENT** as of 2026-11-05 (`Test-Path` → `False`); P00.4 must stop at **S1** until the Lead places the file |
| Provenance of schema field names (CR-0003 §9 above) | **Lead** | open; needed before the manuscript pin wording is fixed |

