# FREEZE — artifact freeze table (canon-drift)

`pending` = artifact not frozen yet. A value may only be replaced by the Lead at the P00
acceptance signature, and only with a hash produced by the documented command:

* single file: `sha256sum <file>`
* whole directory: `bash scripts/seal.sh <dir>`  → `find -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum`

Agents must never edit this table (AGENTS.md R1) and must never invent a hash (AGENTS.md R2).

| key | artifact | sha256 | frozen at | status |
|---|---|---|---|---|
| `manuscript_tex_sha` | `tex/manuscript.tex` | `6b770ea7b657abbad3e270b2e2857228db172096ccd5620a9abf2ab2f6afce1f` | P05 | frozen at P05 (Lead directive): filled state of the manuscript — Lead-delivered `thebibliography` (22 entries) plus the 25 placeholders that a frozen artefact could support. 94 `[TBD]` remain by design (no frozen metric definition / no executed measurement; see `TASK_REPORT_P05.md` §4). Re-fill after the Lead replaces `derived/mining_raw.csv` with the real coding (`scripts/fill_manuscript.py --include-simulated-mining`) and update this row. The built PDF is `tex/build/manuscript.pdf`, sha256 `09094f7160799a333afbfc69cefbe1234de49b2b8186a82da07702c2e349df8e`, 14 pages |
| `protocol_sha` | `docs/EXPERIMENT_PROTOCOL.md` | `fd52a53658e56ce0d1c50063876793bbe05e7b92092ddb8a16523e6f26f92a96` | P04 | re-frozen at P04 by **Lead directive** (2026-11-10): §6 now carries the frozen **Equal Vector Budget Rule** (all E4 methods share the same 200 golden vectors) and §7 now defines **E5** (end-to-end overhead and scalability), superseding the P03b value `1258b024…`. §1, §4 and §8–§10 still read `TO FREEZE`; any further edit changes this hash again and requires a new freeze record (`sha256sum docs/EXPERIMENT_PROTOCOL.md`) |
| `golden_v1_sha` | `vectors/golden_v1.json` | `0785c6cc0ea35eaa63aca595493a76aad8de9565c91783c3d042490f9d0b876f` | P00.4 | frozen @P00.4 (CR-0004 method: 170 OS-anchored + 30 manifest-anchored; supersedes the interim `61b551d6…` build; **co-signed by the Lead**, `docs/SIGNOFFS.md`, P00.4 review 2026-11-05) |
| `corpus_sha` | `derived/corpus_v1.1.json` | `24053f221e6c5499272de2bd2c50114f77cb8294107f0c60cba06c491c9de910` | P02.1 | frozen at P02.1 by **Lead directive** (2026-11-08): 7900 pairs, schema v1.1, seed 42, funnel matches the §3 frozen targets 11/11. Hashed with the single-file command documented above (`sha256sum <file>`); `bash scripts/seal.sh` was **not** used because it requires a directory and exits 2 on a file. The row previously pointed at `raw/` because the corpus seal was planned as a directory hash |
| `pins_digests_sha` | `pins/DIGESTS.json` | `81ab52b51095e17c4455d8f50d53fafac7667abc87c0129ce84281d5883fa31d` | P03b (refreshed), originally P00 close-out | frozen at P00 close-out (Lead decision A; `sha256sum pins/DIGESTS.json`). **Refreshed at P03b** when the `schema` + `canon` blocks were added by Lead decision D4 — the P00 value `b7d6124f…` had gone stale and is superseded. This row was missed in the P03b commit and is corrected at P04 |
| `mining_sha` | `derived/mining_raw.csv` | `a242ab968a196cf864cd5c3ad41ea66e6fabbab51590b59870e3da95e7aa4592` | P04 | frozen at P04 (Lead directive): 400 synthetic rows, 7 columns, LF endings, deterministic under seed 42. **The content is SIMULATED** — the hash pins the file the CI reproduces, it does not certify the labels. Replaced together with the Lead's real coding before submission (the replacement must update this row) |
| `ssot_commit_sha` | git commit containing the frozen SSOT | `5e2b1bf4cf6ab25c28bf2b818977a25b4fe8bf3c` | P00 close-out | frozen at P00 close-out → `5e2b1bf` (last P00 content commit; this FREEZE edit is its child, per Lead decision A) |

## Freeze discipline

1. Once a hash is non-`pending`, the artifact is read-only for every agent (R1, R6).
2. Any intended change to a frozen artifact requires `docs/CHANGE_REQUEST.md` and Lead approval.
3. `pins/DIGESTS.json` becomes the digest backbone for the resolved dependency set; it is
   populated at P00.2 together with the Go commit pin, then sealed into `pins_digests_sha`.
4. `ssot_commit_sha` is the git object id that `git verify-commit` (or `git rev-parse`) resolves
   for the freeze commit; it is intentionally `pending` until the P00 sign-off.
