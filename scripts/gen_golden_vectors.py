#!/usr/bin/env python3
"""Generate the 200 golden vectors for the canon-drift hashing formulas (P00.4, step 3).

Everything here is **synthetic**: inputs are drawn deterministically from the protocol root seed 42
(AGENTS.md R3) — no salt, receipt, credential or patient/payer datum from the DR-TEA pilot is used.

Breakdown (200 total):
    40  leaf_legacy
    40  internal_node
    40  root_chain
    40  leaf_v2
    20  s2_leaf_v1
    20  s2_leaf_v2

Each vector is ``{"type": ..., "input": {...}, "expected_output": "<hex sha256>"}``. The expected
output is produced by ``canon.hashing`` — so the file is a **regression lock**: it pins the behaviour
of the implementation across refactors and languages. It is only independent conformance evidence for
``root_chain`` (validated against the manifest, see TASK_REPORT_P00_4.md §2); for the other five
formulas an external worked example would be required (CR-0005).

Usage:
    .venv/Scripts/python scripts/gen_golden_vectors.py
"""

from __future__ import annotations

import json
import pathlib
import random

import rfc8785

from canon import hashing

SEED = 42
OUT_PATH = pathlib.Path(__file__).resolve().parents[1] / "vectors" / "golden_v1.json"

STATUSES = ("COUNTERSIGNED", "PROVISIONAL", "DISPUTED")
# eclectic payload lengths so that the LP() prefix really exercises 1- and 2-byte lengths
CRED_LENGTHS = (1, 3, 8, 16, 33, 64, 255, 256, 300)


def hex32(rng: random.Random) -> str:
    """32 random bytes as 64 lowercase hex characters."""
    return rng.randbytes(32).hex()


def ascii_blob(rng: random.Random, length: int) -> str:
    """Deterministic printable ASCII blob of the requested length."""
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789-_"
    return "".join(rng.choice(alphabet) for _ in range(length))


def build_vectors(rng: random.Random) -> list[dict]:
    vectors: list[dict] = []

    for _ in range(40):
        seq = rng.randrange(1, 1_000_000)
        h = hex32(rng)
        receipt_hash = hex32(rng)
        status = rng.choice(STATUSES)
        vectors.append(
            {
                "type": "leaf_legacy",
                "input": {"seq": seq, "h": h, "receipt_hash": receipt_hash, "status": status},
                "expected_output": hashing.leaf_legacy(seq, h, receipt_hash, status).hex(),
            }
        )

    for _ in range(40):
        left = hex32(rng)
        right = hex32(rng)
        vectors.append(
            {
                "type": "internal_node",
                "input": {"left": left, "right": right},
                "expected_output": hashing.internal_node(bytes.fromhex(left), bytes.fromhex(right)).hex(),
            }
        )

    for _ in range(40):
        j = rng.randrange(1, 1_000_000)
        r_prev = hex32(rng)
        merkle_root = hex32(rng)
        vectors.append(
            {
                "type": "root_chain",
                "input": {"j": j, "r_prev": r_prev, "merkle_root": merkle_root},
                "expected_output": hashing.root_chain(j, bytes.fromhex(r_prev), bytes.fromhex(merkle_root)).hex(),
            }
        )

    for index in range(40):
        pid_32 = hex32(rng)
        # a realistic canonical payload: the JCS bytes of a small synthetic receipt object
        canonical = rfc8785.dumps({"batch": index + 1, "digest": hex32(rng), "status": rng.choice(STATUSES)})
        vectors.append(
            {
                "type": "leaf_v2",
                "input": {"pid_32": pid_32, "canonical_bytes": canonical.hex()},
                "expected_output": hashing.leaf_v2(bytes.fromhex(pid_32), canonical).hex(),
            }
        )

    for _ in range(20):
        cred_id = ascii_blob(rng, rng.choice(CRED_LENGTHS))
        status_nonce = hex32(rng)
        vectors.append(
            {
                "type": "s2_leaf_v1",
                "input": {"cred_id": cred_id, "status_nonce": status_nonce},
                "expected_output": hashing.s2_leaf_v1(cred_id, status_nonce).hex(),
            }
        )

    for _ in range(20):
        epid_32 = hex32(rng)
        cred_id = ascii_blob(rng, rng.choice(CRED_LENGTHS))
        status_nonce = ascii_blob(rng, rng.choice(CRED_LENGTHS))
        vectors.append(
            {
                "type": "s2_leaf_v2",
                "input": {"epid_32": epid_32, "cred_id": cred_id, "status_nonce": status_nonce},
                "expected_output": hashing.s2_leaf_v2(bytes.fromhex(epid_32), cred_id, status_nonce).hex(),
            }
        )

    return vectors


def main() -> int:
    rng = random.Random(SEED)
    vectors = build_vectors(rng)

    if len(vectors) != 200:
        raise SystemExit(f"expected 200 vectors, generated {len(vectors)}")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(vectors, indent=2) + "\n", encoding="utf-8", newline="\n")

    counts: dict[str, int] = {}
    for vector in vectors:
        counts[vector["type"]] = counts.get(vector["type"], 0) + 1
    print(f"wrote {OUT_PATH.name}: {len(vectors)} vectors, seed={SEED}")
    for kind in ("leaf_legacy", "internal_node", "root_chain", "leaf_v2", "s2_leaf_v1", "s2_leaf_v2"):
        print(f"  {kind:<14} {counts.get(kind, 0)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
