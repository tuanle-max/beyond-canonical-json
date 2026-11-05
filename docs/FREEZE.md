# FREEZE — artifact freeze table (canon-drift)

`pending` = artifact not frozen yet. A value may only be replaced by the Lead at the P00
acceptance signature, and only with a hash produced by the documented command:

* single file: `sha256sum <file>`
* whole directory: `bash scripts/seal.sh <dir>`  → `find -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum`

Agents must never edit this table (AGENTS.md R1) and must never invent a hash (AGENTS.md R2).

| key | artifact | sha256 | frozen at | status |
|---|---|---|---|---|
| `manuscript_tex_sha` | `tex/manuscript.tex` | pending | — | pending |
| `protocol_sha` | `docs/EXPERIMENT_PROTOCOL.md` | pending | — | pending |
| `golden_v1_sha` | `vectors/golden_v1.json` | `0785c6cc0ea35eaa63aca595493a76aad8de9565c91783c3d042490f9d0b876f` | P00.4 | frozen @P00.4 (CR-0004 method: 170 OS-anchored + 30 manifest-anchored; supersedes the interim `61b551d6…` build; **co-signed by the Lead**, `docs/SIGNOFFS.md`, P00.4 review 2026-11-05) |
| `corpus_sha` | `raw/` (corpus seal) | pending | — | pending |
| `pins_digests_sha` | `pins/DIGESTS.json` | pending | — | pending |
| `ssot_commit_sha` | git commit containing the frozen SSOT | pending | — | pending |

## Freeze discipline

1. Once a hash is non-`pending`, the artifact is read-only for every agent (R1, R6).
2. Any intended change to a frozen artifact requires `docs/CHANGE_REQUEST.md` and Lead approval.
3. `pins/DIGESTS.json` becomes the digest backbone for the resolved dependency set; it is
   populated at P00.2 together with the Go commit pin, then sealed into `pins_digests_sha`.
4. `ssot_commit_sha` is the git object id that `git verify-commit` (or `git rev-parse`) resolves
   for the freeze commit; it is intentionally `pending` until the P00 sign-off.
