# P03 ENTRY CLOSURE (R3 recovery) — progress; not all gates PASS; no freeze; Stage 1 not executed

## Genuine progress this pass
- **Docker Linux engine available** (`docker version` → Server 29.8.2 linux/amd64; WSL2 `docker-desktop` Running). Infrastructure migration path exists.
- **WP-R2 NFC conformance FIXED and PASSING (Python):** official Unicode 15.0.0 `NormalizationTest.txt`
  (sha256 `fb9ac8cc…`): **19,074 records / 95,370 assertions / 95,370 passed / 0 failed / 0 skipped**
  with the directive's clause set (c1→c2, c2→c2, c3→c2, c4→c4, c5→c4). `full_conformance: true`.
- **WP-R3 verifier extended & passing (exit 0, `_fail: []`):** strict `COMMITMENT_V3_KAT.P03FINAL` checks —
  exact cardinalities, leaf-from-preimage, roots recomputed from leaves, node preimages, same-multiset/different-sequence,
  one-factor profile/construction, empty-root preimage `0x0200` == `sha256(0x0200)`; plus 630-leg J01 replay,
  300 pairs present, R4 71 + R4a 21 replay, all detached lock bindings, package checksums. Read-only.

## Still open (gates not all PASS ⇒ NO freeze, NO Stage 1)
- **EG06 PARTIAL:** 12 boundary pair relationships not recomputed inside the verifier.
- **EG08/EG09/EG10(Go) PARTIAL:** Go must be executed in the Docker Linux container
  (`go run` smoke → `norm.Version`; Go `unicode_nfc_conformance.go` over the pinned corpus).
  Windows host still blocks `compile.exe`; the container path is available but not yet run.
- **EG11 PARTIAL:** WP-R4's seven new mutations not yet executed (prior 7 remain).

## Consequences
EG01–EG15 are not all PASS ⇒ per §9 the authoritative freeze is **not** recorded and Stage 1 is **not** begun.
No implementation created; P04 untouched; manuscript @40376da untouched; identifiers unchanged
(`caa2f3e5…`, `d1e46eb5…`).

## Next exact actions to close
1. `docker run` a pinned `golang` image (linux/amd64) → `go version`, `go mod download/verify`, `go run` smoke
   printing `norm.Version`; run Go NFC conformance over the same pinned corpus → EG08/EG09/EG10(Go).
2. Add boundary 12-pair recomputation to the verifier → EG06.
3. Execute WP-R4 seven mutations → EG11.
Then recompute EG; if all PASS → freeze attestation + Stage 1.
