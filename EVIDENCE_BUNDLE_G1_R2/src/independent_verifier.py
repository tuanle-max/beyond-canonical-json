"""Independent Merkle / profile-binding verifier (G2-R2). Stdlib only; does NOT import the pipeline."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib

DOMAIN = b"\x00\x02"


def verify_proof(leaf_hex, root_hex, proof_path):
    current = bytes.fromhex(leaf_hex)
    for position, sibling_hex in proof_path:
        sibling = bytes.fromhex(sibling_hex)
        current = hashlib.sha256(sibling + current).digest() if position == "L" \
            else hashlib.sha256(current + sibling).digest()
    return current == bytes.fromhex(root_hex)


def leaf_from(canonical_hex, pid_sem_hex, v_commit_hex):
    return hashlib.sha256(DOMAIN + bytes.fromhex(pid_sem_hex) + bytes.fromhex(v_commit_hex)
                          + bytes.fromhex(canonical_hex)).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--traces", required=True)
    ap.add_argument("--known-answer", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    traces = json.loads(pathlib.Path(args.traces).read_text(encoding="utf-8"))
    genuine = traces["proofs"]

    positive = []
    for p in genuine:
        ok = verify_proof(p["leaf_hash"], p["root_hash"], p["proof_path"]) and \
            (leaf_from(p["canonical_bytes_hex"], p["pid_sem_hex"], p["v_commit_hex"]) == p["leaf_hash"])
        positive.append({"case_id": p["case_id"], "pass": ok})

    g = genuine[0]
    base = {"canonical_bytes_hex": g["canonical_bytes_hex"], "pid_sem_hex": g["pid_sem_hex"],
            "v_commit_hex": g["v_commit_hex"], "leaf_hash": g["leaf_hash"], "root_hash": g["root_hash"],
            "proof_path": g["proof_path"]}
    tamper = [
        ("swapped_leaf_hash", {**base, "leaf_hash": "0" * 64}),
        ("truncated_proof_path", {**base, "proof_path": g["proof_path"][:-1]}),
        ("wrong_root", {**base, "root_hash": "f" * 64}),
        ("wrong_pid_sem", {**base, "leaf_hash": leaf_from(g["canonical_bytes_hex"], "0" * 64,
                                                          g["v_commit_hex"])}),
        ("reordered_proof_path", {**base, "proof_path": list(reversed(g["proof_path"]))}),
    ]
    negative = []
    for name, t in tamper:
        negative.append({"tamper": name, "pass": verify_proof(t["leaf_hash"], t["root_hash"],
                                                              t["proof_path"])})

    kat = json.loads(pathlib.Path(args.known_answer).read_text(encoding="utf-8"))["vectors"]
    kat_checks = []
    for k in kat:
        kat_checks.append({"id": k["id"] + "-proof", "pass": verify_proof(k["leaf_hash"], k["root_hash"],
                                                                          k["proof_path"])})
        kat_checks.append({"id": k["id"] + "-leaf", "pass":
                           leaf_from(k["canonical_bytes_hex"], k["pid_sem_hex"], k["v_commit_hex"])
                           == k["leaf_hash"]})

    result = {
        "positive": {"passed": sum(1 for x in positive if x["pass"]), "total": len(positive)},
        "negative": {"passed": sum(1 for x in negative if x["pass"]), "total": len(negative)},
        "known_answer": {"passed": sum(1 for x in kat_checks if x["pass"]), "total": len(kat_checks)},
        "positive_detail": positive, "negative_detail": negative, "known_answer_detail": kat_checks,
    }
    pathlib.Path(args.out).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n",
                                      encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("positive", "negative", "known_answer")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())