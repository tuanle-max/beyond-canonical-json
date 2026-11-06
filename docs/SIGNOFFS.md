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
| **P00.4** | 2026-11-05 | **PASS** | `TASK_REPORT_P00_4.md`, `py/canon/hashing.py`, `vectors/golden_v1.json` (`0785c6cc…`), `derived/legacy_validation.csv`, `derived/os_hash_evidence.log`, `docs/FREEZE.md`, commits `a9ab5b9…3d0f418` | A1–A6 met under **CR-0004 Option 3**: 170/200 vectors OS-anchored (`Get-FileHash`, `certutil` cross-check, 170-row evidence log) + 30/200 manifest-anchored; 30/30 root-chain match is implementation↔generator agreement because the manifest is synthetic (**CR-0005 kept OPEN for the P00.5 mainnet injection**). Interim build `61b551d6…` superseded by `0785c6cc…` before co-sign, so R6 holds. `golden_v1_sha` now co-signed. |
| **P00.5** | 2026-11-05 | **PASS** | `TASK_REPORT_P00_5.md`, `docs/LINUX_SMOKE_CONFIRMATION.md`, `runs/20261105T181958Z_P00.5-smoke/`, commits `5530c7a` + `5e2b1bf` | A1 PASS: Linux re-run of `make smoke` → 20/20 byte-identical, all three legs `a7654a53…89985`, **identical to the Windows 15:36Z run** (cross-platform consistency; Windows Device Guard block recorded and closed via Linux). A2 PASS with **warning**: TeX build exit 0 but **14 pages > 12** — content decision outstanding. A3/A4 PASS. |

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
10. **CR-0004 — Option 3 accepted (P00.4)**: `expected_output` for the non-`root_chain` vectors must
    be produced by an **OS-level** hash tool, breaking the self-referential loop. Execution: 170
    vectors via `Get-FileHash -Algorithm SHA256` over the raw pre-image files (batched invocation),
    cross-checked with `certutil -hashfile`, plus a 170-row evidence log; 30 `root_chain` vectors stay
    anchored on the manifest's `r_curr`.
11. **`hashing.py` pre-image API accepted**: the six `*_pre_image()` builders are the sanctioned way to
    give the OS tool exactly the bytes the formulas hash — no duplicated formula logic. Behaviour
    unchanged (the interim vector build still recomputed 200/200 after the refactor).
12. **Supersession before co-sign accepted**: the interim vector build `61b551d6…` was replaced by
    `0785c6cc…` *before* the Lead co-signed, so R6 is intact; the old bytes stay in git history
    (`f05ab55`). `golden_v1_sha` is now co-signed in `docs/FREEZE.md`.

## Still open (not part of these sign-offs)

| item | owner | state |
|---|---|---|
| `docs/FREEZE.md` | **Lead** | **three frozen, three pending**: frozen = `golden_v1_sha` (P00.4, co-signed), `pins_digests_sha` + `ssot_commit_sha` (P00 close-out); pending = `manuscript_tex_sha` @P05, `protocol_sha` + `corpus_sha` @P02 |
| P00.5 — Go leg re-run on Linux, must match `a7654a53…89985` | agent, next phase | hooks in `TASK_REPORT_P00_2.md` §11 |
| Manuscript pin wording (CR-0001 closing line) | Lead | “amended at results-fill stage; agent must not edit tex/” |
| `schema/*` (P00.3) and `vectors/golden_v1.json` (P00.4) | done | `schema/*` signed in P00.3; `vectors/golden_v1.json` frozen **and signed** in P00.4 (`0785c6cc…`) |
| **CR-0005** — `docs/drtrea_mainnet_manifest.json` is **synthetic** (`tx_synthetic_*`, `synthetic_merkle_*`), so A1 is implementation↔generator agreement | **Lead** | **OPEN**, per Lead decision: mainnet injection deferred to **P00.5**; frozen vectors do not need to change |
| Provenance of schema field names (CR-0003 §9 above) | **Lead** | open; needed before the manuscript pin wording is fixed |

## Phase P00 close-out (2026-11-05)

All five P00 tasks are signed: **P00.1 PASS · P00.2 PASS · P00.3 PASS · P00.4 PASS · P00.5 PASS**.

| item | state |
|---|---|
| `golden_v1_sha` (`vectors/golden_v1.json`) | frozen + Lead-co-signed — `0785c6cc0ea35eaa63aca595493a76aad8de9565c91783c3d042490f9d0b876f` |
| `pins_digests_sha` (`pins/DIGESTS.json`) | **frozen** at close-out — `b7d6124fc1dd26ad8ef04dbaa3d475f0c1f987e0efad5b358aaeb9452a71e7f4` |
| `ssot_commit_sha` | **frozen** at close-out — `5e2b1bf` (`5e2b1bf4cf6ab25c28bf2b818977a25b4fe8bf3c`; last P00 content commit, the FREEZE edit is its child) |
| `manuscript_tex_sha` | pending **@P05** (per Lead) |
| `protocol_sha`, `corpus_sha` | pending **@P02** (per Lead) |
| TeX PDF | builds clean (exit 0) but **14 pages > 12** — A2 warning, Lead decides what to cut |
| CR-0005 (synthetic manifest → real mainnet batches) | **OPEN** — rerun `scripts/validate_legacy_chain.py` when supplied; frozen vectors unaffected |
| CR-0003 §9 (provenance of schema field names) | **OPEN** — needed before the manuscript pin wording is fixed |

### Transmission note (why two items are still pending)

The Lead's two code blocks in this message arrived as **placeholders** (`123456789`, `1234`).
Consequently:

1. the P00.5 row above is transcribed from the surrounding instructions (review table content was
   lost) — correct freely if the wording differs;
2. the close-out was executed after the Lead re-sent the decision (**option A**): `pins_digests_sha` and `ssot_commit_sha` frozen in `docs/FREEZE.md`, committed as `chore(close-out): freeze pins_digests_sha + ssot_commit_sha`, and tagged **`p00-close`** on that commit.

## P00.6 Sign-off (Lead, 2026-11-07)

- **Status**: CLOSED as "divergence finding"
- **Verdict**: Agent correctly identified spec<->implementation divergence (CR-0006)
- **Artifact**: Authentic (30/30 match with artifact's own formula from seed 42)
- **Manuscript formula**: Retained (stronger cryptographic design)
- **Decision**: Divergence reported as finding, not fixed
- **CR-0005**: Remains OPEN (synthetic manifest still valid for regression testing)
- **CR-0006**: OPEN - documented spec<->implementation divergence in DR-TEA
- **Gate P01.3**: UNBLOCKED (P00.6 closed as finding)

## Gate Status Update (2026-11-07)

- **P00.6**: CLOSED as "divergence finding" (CR-0006 documented). No longer blocks P01.3.
- **P01.1**: IMPLEMENTED - all gate items except B4 (Lead code review) are green.
  commits on `exp/p01`: `fix(boo): apply CR-0007 amendments`, `feat(boo): generate 100 golden pairs`,
  `test(boo): golden set 100/100 verdict match`.
  - **B1 golden set: 100/100 PASS** (100 pairs, seed 42, status final; `golden_set: pairs=100 eq=50
    negative=35 abstain=15 mismatches=0`). Split 50 Eq / 50 negative, per approved policy.
  - **Policy B1: APPROVED (50/50 split)** by Lead 2026-11-07; executed by
    `scripts/gen_boo_golden.py` (committed; byte-reproducible, current hash `581946f7...` after P01.1b).
  - **CR-0007: RESOLVED (2026-11-07)** - (4) 1000 ms tolerance and (7) strict hex64 amended in code;
    (2)(3)(5)(6) confirmed implicitly by the B1 policy; (1) alias map used as implemented.
  - **CR-0007(1): code-aligned (P01.1b, 2026-11-07)** - ratified alias table
    (COUNTERSIGNED <- countersigned|paid|settled|completed; PROVISIONAL <- provisional|pending|awaiting;
    DISPUTED <- disputed|rejected|failed), out-of-table status => Neq StatusUnknown, and the record
    schemas now reject unknown top-level keys (SchemaUnknown) so `schema` stays in the pair envelope.
    Golden set regenerated: 100 pairs, 50 Eq / 50 negative unchanged, hash 581946f7... (byte-identical
    across Windows and Linux); cargo test = 22 pass.
  - **B2** (dependency isolation), **B3** (abstain coverage), **B5** (5 NC): PASS.
  - **B4 (Lead review of types.rs + equiv.rs, merge approval): OPEN** - the agent does not merge.
- **P01.3**: UNBLOCKED with respect to P00.6; waits only for P01.1 = merge-approved (B4).
- **Ledger unchanged**: `py/canon/hashing.py` and `vectors/golden_v1.json` (`0785c6cc...`) untouched;
  no `golden_v2.json` created; `docs/FREEZE.md` untouched.
## Process Deviation Record (PD-0001)

- **Recorded**: 2026-11-08 - **execution date**: 2026-11-06 (no backdating)
- **Fact**: the P01.3 prompt required B4(P01.1)=signed and P01.2b=PASS. At execution time this
  file recorded B4=OPEN and no P01.2b artifact existed. The Lead issued the gated prompt without
  closing the gates; the agent executed it and flagged the mismatch instead of editing this file.
- **Impact**: `py/canon/pipeline.py` imports only `canon.hashing` + `rfc8785`. P01.3 acceptance
  (200/200 vectors, framing injectivity, verifier semantics) does not depend on P01.2b outputs or on
  the BOO merge state, so no scientific result is invalidated.
- **Remediation**: (1) P01.2b executed 2026-11-08 as remediation; (2) Lead performs the B4 review and
  signs; (3) this file carries the actual dates plus this note.
- **Prevention**: contract amendment R11 (AGENTS.md v1.1, Lead-owned).

### P01.3 - pipeline adapters (executed under PD-0001)

- **Status**: IMPLEMENTED, awaiting Lead signature. Results valid per the PD-0001 impact analysis.
- Commits on `exp/p01`: `feat(pipeline): S1/S2 adapters with E_cut verifier`,
  `test(pipeline): 200 golden vectors, framing fuzz, verifier`, `docs(report): P01.3 pipeline
  adapters`.
- Evidence: 200/200 frozen vectors (`vectors/golden_v1.json`, unchanged `0785c6cc...`), 2000-case
  framing fuzz, verifier P3 cases, container run 119 passed / 0 skipped
  (`runs/20261106T024243Z_P01.3-pipeline/run.log`); `py/canon/hashing.py` 0 lines changed.
---

## P02.1 Sign-off (Lead, 2026-11-08)

- **Verdict:** PASS - Funnel 11/11 match, UCR=0, corpus sealed.
- **Deviations Approved:**
  1. `schema_version` uses valid enum (`k12_core`/`e9_extended`) instead of literal "1.1" to prevent
     mass invalidation (correct engineering judgment).
  2. `sha256sum <file>` used instead of `seal.sh` for single-file hashing (correct POSIX practice).
- **Artefacts:** `derived/corpus_v1.1.json` (sha256: 24053f221e6c5499272de2bd2c50114f77cb8294107f0c60cba06c491c9de910), read-only.
- **Scope signed:** `chore(protocol): freeze §2/§3 v1.1` + `feat(corpus): generate and seal 7900 pairs
  v1.1` on `exp/p02`; host 175 passed / 1 skipped, container 176 passed / 0 skipped, `make lint-canon`
  6/6 at signature time.
- **Next:** P02.2 (Salt fixtures F1/F2 + protocol_sha freeze).

> Transcribed by the agent from the Lead 2026-11-08 sign-off message (section II). The wording of the
> verdict and of both approved deviations is the Lead own; the agent added only the scope and
> reproduction lines.