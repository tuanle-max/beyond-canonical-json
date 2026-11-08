# G2-R2 VERIFICATION REPORT — INDEPENDENT PROOF VERIFICATION

Date: 2026-11-08
Agent: src/independent_verifier.py (standalone, stdlib only)

## Scope
Export the Merkle proof traces produced by `src/g2_actual_pipeline.py` on the 140-case replay,
re-verify them with a from-scratch verifier that does **not** import the pipeline, add known-answer
vectors, and run positive/negative tests.

## Trace composition (Task 4)
`proofs/merkle_proof_traces.json` exports **70** proof traces with fields `case_id`,
`canonical_bytes_hex`, `leaf_hash`, `root_hash`, `proof_path` (`[[L|R, sibling_hex], ...]`),
`pid_sem_hex`, `v_commit_hex`, `expected_valid=true`.

| cohort | count |
|--------|-------|
| equivalent a-legs (valid commitments) | 50 |
| profile-mismatch (valid commitments, rejected under binding check) | 10 |
| regression (valid commitments, detected) | 10 |
| **total exported** | **70** |
| Merkle root | `4d487975a0e42cef151fade8cdd1836fa1db519b92ebb573847b50b6cdbb4758` |

> **Note on the prompt's "20 ambiguous":** the G2 actual pipeline is fail-closed, so **ambiguous cases
> produce no leaf** and are therefore absent from the traced set. The 70 traces are exactly the 70 leaves
> the pipeline commits (50 equivalent + 10 profile-mismatch + 10 regression). This is the actual data; no
> change was made to invent "20 not-rejected ambiguous" traces.

## Independent verifier (Task 5)
`src/independent_verifier.py` imports only the standard library and re-implements:
- `verify_proof(leaf_hash, root_hash, proof_path)` — bottom-up recomputation of the Merkle root.
- profile binding — re-derives `leaf = H(0x00||0x02||pid_sem||v_commit||F_Pi)` and compares it to the
  exported `leaf_hash` (a one-way hash cannot be "decoded" to extract `pid_sem`; the check is
  recompute-and-compare, which is the correct binding test).

## Results (Task 6) — `proofs/verification_results.json`

| suite | passed / total | gate |
|-------|----------------|------|
| positive (genuine traces) | **70 / 70** | PASS |
| negative (tampered) | **0 / 5** | PASS |
| known-answer | **6 / 6** | PASS |

Negative cases (all correctly rejected):
1. `swapped_leaf_hash` — leaf replaced with `0*64`.
2. `truncated_proof_path` — last sibling removed.
3. `wrong_root` — root replaced with `f*64`.
4. `wrong_pid_sem` — leaf recomputed with the wrong profile id.
5. `reordered_proof_path` — sibling path reversed.

## Known-answer vectors (Task 7) — `proofs/known_answer_vectors.json`
Three vectors with fixed (hardcoded) canonical input bytes and independently pre-computed leaf and root
values (computed with `hashlib` only, no pipeline/KAT coupling):
- KAT-1: single leaf (`{"minor":25000}`) — root == leaf, empty path.
- KAT-2: two leaves (`{"cur":"USD"}`, `{"cur":"VND"}`) — root = H(L1‖L2).
- KAT-3: three leaves (odd-tree) — exercises leaf duplication at the next level.

Each vector verifies both its proof (`-proof`) and its recomputed leaf (`-leaf`): 6/6.

## Gate
**G2-R2 PASS**: 70/70 positive, 0/5 negative, 6/6 known-answer.

## Caveats (unchanged)
- Canonicalization uses the third-party `rfc8785` library (pinned); the business oracle
  (`beta_S`/`T_S`) remains the single author implementation in `jcommon.py`, so the paper's
  correlated-error caveat still applies. No dependency is missing; `rfc8785==0.1.3` is the only
  non-stdlib requirement.

## R3-B (P0-02) re-derivation note
At R3-B the commitment domain-separation parameters were re-derived from canonical manifests
(`pid_sem_32 = sha256(JCS({schema:"drtea-payment",version:"1.0",
rules:["timestamp-iso8601-utc-required","amount-decimal-2-round-half-up","unicode-nfc"]}))` =
`d7deab479d10601d1bd5b483e64f5889b97479aa6125f7b08cda8db7e30bd0ab`,
`v_commit_4 = sha256(JCS({algorithm:"sha256",tree:"binary",domain_sep:"0x0002"}))[:4]` =
`b5642feb`), replacing the ad-hoc hardcoded strings `sha256("sem-profile-v1")` /
`sha256("v-commit-1")[:4]`. This changes only the commitment **values** (the Merkle root moved
`13eb2041…` → `4d487975…`); every behavioural metric in `derived/results/g2_actual_replay_results.json`
is unchanged (220/220 canonical, 50/50 identical, 50/50 distinct, 20/20 fail-closed, 10/10 rejected,
10/10 detected, 70/70 proofs). Verified positive 70/70, negative 0/5, known-answer 6/6.