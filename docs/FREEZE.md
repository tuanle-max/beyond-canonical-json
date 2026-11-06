# FREEZE — artifact freeze table (canon-drift)

`pending` = artifact not frozen yet. A value may only be replaced by the Lead at the P00
acceptance signature, and only with a hash produced by the documented command:

* single file: `sha256sum <file>`
* whole directory: `bash scripts/seal.sh <dir>`  → `find -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum`

Agents must never edit this table (AGENTS.md R1) and must never invent a hash (AGENTS.md R2).

| key | artifact | sha256 | frozen at | status |
|---|---|---|---|---|
| `manuscript_tex_sha` | `tex/manuscript.tex` | pending | — | pending |
| `protocol_sha` | `docs/EXPERIMENT_PROTOCOL.md` | `1258b024500dd1fbdc2dfc65b0f556792b6e59d6a8c187b2c18e25130315c54e` | P03b | re-frozen at P03b by **Lead directive** (2026-11-09, decisions D2/D3/D5): §5 (Metrics Dictionary), §6 (Baselines B0–B3) and §7 (E3/E3b/E4 design) now carry the Lead's verbatim text and no longer read `TO FREEZE`, so the previous P02.2 value `95850e88…` is superseded. §1, §4 and §8–§10 still read `TO FREEZE`; any further edit changes this hash again and requires a new freeze record (`sha256sum docs/EXPERIMENT_PROTOCOL.md`) |
| `golden_v1_sha` | `vectors/golden_v1.json` | `0785c6cc0ea35eaa63aca595493a76aad8de9565c91783c3d042490f9d0b876f` | P00.4 | frozen @P00.4 (CR-0004 method: 170 OS-anchored + 30 manifest-anchored; supersedes the interim `61b551d6…` build; **co-signed by the Lead**, `docs/SIGNOFFS.md`, P00.4 review 2026-11-05) |
| `corpus_sha` | `derived/corpus_v1.1.json` | `24053f221e6c5499272de2bd2c50114f77cb8294107f0c60cba06c491c9de910` | P02.1 | frozen at P02.1 by **Lead directive** (2026-11-08): 7900 pairs, schema v1.1, seed 42, funnel matches the §3 frozen targets 11/11. Hashed with the single-file command documented above (`sha256sum <file>`); `bash scripts/seal.sh` was **not** used because it requires a directory and exits 2 on a file. The row previously pointed at `raw/` because the corpus seal was planned as a directory hash |
| `pins_digests_sha` | `pins/DIGESTS.json` | `b7d6124fc1dd26ad8ef04dbaa3d475f0c1f987e0efad5b358aaeb9452a71e7f4` | P00 close-out | frozen at P00 close-out (Lead decision A; `sha256sum pins/DIGESTS.json`) |
| `ssot_commit_sha` | git commit containing the frozen SSOT | `5e2b1bf4cf6ab25c28bf2b818977a25b4fe8bf3c` | P00 close-out | frozen at P00 close-out → `5e2b1bf` (last P00 content commit; this FREEZE edit is its child, per Lead decision A) |

## Freeze discipline

1. Once a hash is non-`pending`, the artifact is read-only for every agent (R1, R6).
2. Any intended change to a frozen artifact requires `docs/CHANGE_REQUEST.md` and Lead approval.
3. `pins/DIGESTS.json` becomes the digest backbone for the resolved dependency set; it is
   populated at P00.2 together with the Go commit pin, then sealed into `pins_digests_sha`.
4. `ssot_commit_sha` is the git object id that `git verify-commit` (or `git rev-parse`) resolves
   for the freeze commit; it is intentionally `pending` until the P00 sign-off.
