# SIGNOFFS — acceptance record (canon-drift)

This file records the Experiment Lead's acceptance decision per task. It is the only file where a
verdict is written; implementation agents execute the decision, they do not author it (AGENTS.md
ROLE / R1). `docs/FREEZE.md` remains the SSOT for artifact hashes and is not touched by agents.

## Acceptance log

| task | date | verdict | deliverable / evidence | notes |
|---|---|---|---|---|
| **P00.1** | 2026-11-05 | **PASS** | `TASK_REPORT.md`, `logs/env_versions.txt`, commit `9b0b174` | Skeleton + environment. A3 node sub-item was blocked (npm pin unresolvable) and escalated as CR-0001; resolved in P00.2. `tex/llncs.cls` (S3) supplied by the Lead after this task. |
| **P00.2** | 2026-11-05 | **PASS** | `TASK_REPORT_P00_2.md`, `pins/DIGESTS.json`, `runs/20261105T153607Z_P00.2-smoke/`, `runs/20261105T153621Z_P00.2-test/`, commits `7a77cf4…4c515a9` | B1–B8 all met. B2 is signed on the 15:36Z green run (20/20 byte-identical, digest `a7654a53…89985`); re-execution on the authoring host is blocked by Windows App Control and was accepted as an environmental limitation (decision **B**), with the clean re-run deferred to P00.5 on the Linux box. |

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

## Still open (not part of these sign-offs)

| item | owner | state |
|---|---|---|
| `docs/FREEZE.md` — six hashes (`manuscript_tex_sha`, `protocol_sha`, `golden_v1_sha`, `corpus_sha`, `pins_digests_sha`, `ssot_commit_sha`) | Lead | all `pending`; frozen only at the P00 close-out signature |
| P00.5 — Go leg re-run on Linux, must match `a7654a53…89985` | agent, next phase | hooks in `TASK_REPORT_P00_2.md` §11 |
| Manuscript pin wording (CR-0001 closing line) | Lead | “amended at results-fill stage; agent must not edit tex/” |
| `schema/*` (P00.3) and `vectors/golden_v1.json` (P00.4) | next tasks | untouched by P00.1/P00.2 |

