# P03_ENTRY_CLOSURE_REPORT — STOPPED (blockers; no freeze; no Stage 1)

## Completed
- **WP-A (commitment KAT repair): PASS.** `COMMITMENT_V3_KAT.P03FINAL.jsonl` with correct cardinalities
  (empty=0, single=1, two=2, three=3, five=5, duplicate=3, ordered=5, permutation=5, changed_pid=2,
  changed_construction=2), full leaf preimages, internal-node preimages+digests, recursive+stack roots;
  empty-root preimage 0x0200 recorded. All leaves recomputed from preimages, all roots recomputed from
  leaves (`p03_kat_fix.py` → all true). Permutation = same multiset, different sequence, different root.
  changed_pid/changed_construction vary exactly one factor. Defective preflight KAT preserved.
- **WP-C (partial):** Python 3.12.9 / unicodedata 15.0.0 / rfc8785 0.1.3 verified. Go toolchain
  go1.27.3 present; modules `golang.org/x/text v0.19.0`, `github.com/gowebpki/jcs v1.0.1` resolved
  and `go mod verify` = "all modules verified" (`go.mod`, `go.sum`, `GO_MODULE_RESOLUTION.log`).
- **WP-D (partial):** implementation allowlist corrected to REMOVE the J01 source corpus / reconstructed
  inputs (evaluator-only).

## Blockers (per §11 — STOP)
1. **Go execution blocked by host policy.** `go run`/`go build` fail with
   "An Application Control policy has blocked this file (compile.exe)". Therefore the Go build/executable
   and the Go Unicode normalization-table version cannot be verified. → EG08(exe), EG09, EG10(Go) BLOCKED.
2. **Python NFC conformance not established.** Official Unicode 15.0.0 `NormalizationTest.txt`
   (sha256 fb9ac8cc…) was obtained, but the assertions did not pass with the in-progress parser
   (UAX#15 clause-set still being resolved; `full_conformance:false`). Not claimed as passing.
   → EG10 FAIL.
3. **Verifier extension incomplete (WP-B)** and **targeted mutations not executed (WP-E)**.
   → EG04/EG05/EG06/EG11/EG13 not fully satisfied.

Because EG01–EG15 are **not all PASS**, per §8 the authoritative K-v2 freeze is **NOT** recorded, and per
§9 Stage 1 is **NOT** begun. No K_V2_FREEZE_ATTESTATION is created. Candidate identifiers unchanged
(`pid_sem_v2 = caa2f3e5…`, `construction_digest = d1e46eb5…`); no normative policy changed.

## Preserved
All prior evidence (P02, R4, R4a, preflight archives) and `tex/v18.tex` @40376da untouched.
WP-A output is a genuine, independently recomputed correction and is available for the next pass.

## Required to unblock
- A Go toolchain permitted to compile/execute (or an approved alternative environment), to verify
  `golang.org/x/text` normalization version and to run Stage 1 Agent B.
- A completed, correct UAX#15 NFC conformance runner (Python + Go) over the digest-pinned corpus.
- WP-B verifier extension to `P03FINAL` artifacts and WP-E mutations.
