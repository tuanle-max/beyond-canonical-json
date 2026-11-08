"""J03 and J04 - Controls and Verifier Replay (Gate G1, PHASE 1).

J03: 20 benign mutations (added _comment / shuffled keys) plus 20 profile mismatches, run through A2.
J04: 100 events through mock Py/JS adapters -> T_S -> Merkle root -> inclusion proof -> mock verifier.

    python3 scripts/run_j03_j04_controls.py --seed 42
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jcommon as J  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "derived" / "results"
PID_SEM = "sem-profile-v1"
PID_WRONG = "sem-profile-v2"


def _f_a2(doc, pid=PID_SEM):
    tv = J.typed(doc)
    if tv is None:
        return None
    tv = dict(tv)
    tv["pid"] = pid
    return J.canonical(tv)


def j03(seed: int) -> dict:
    benign_fp = 0
    for i in range(20):
        doc = J.equiv_pair(J.FAMILIES[0], i)["input_a"]
        base = _f_a2(doc, PID_SEM)
        mutated = dict(doc)
        mutated["_comment"] = "benign note %d" % i
        # shuffle key order (does not change canonical form)
        mutated = dict(reversed(list(mutated.items())))
        after = _f_a2(mutated, PID_SEM)
        if base != after:
            benign_fp += 1
    mismatch_detect = 0
    for i in range(20):
        doc = J.equiv_pair(J.FAMILIES[1], i)["input_a"]
        committed = _f_a2(doc, PID_SEM)
        verifier = _f_a2(doc, PID_WRONG)
        if committed != verifier:
            mismatch_detect += 1
    return {"task": "J03", "seed": seed, "generated_by": "scripts/run_j03_j04_controls.py",
            "config": "A2",
            "benign_false_positive": [benign_fp, 20],
            "profile_mismatch_detect": [mismatch_detect, 20]}


def _merkle_root(leaves):
    level = list(leaves)
    if not level:
        return b""
    while len(level) > 1:
        nxt = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else level[i]
            nxt.append(hashlib.sha256(left + right).digest())
        level = nxt
    return level[0]


def _inclusion_proof(leaves, index):
    level = list(leaves)
    idx = index
    proof = []
    while len(level) > 1:
        if idx % 2 == 0:
            sib_idx = idx + 1 if idx + 1 < len(level) else idx
            proof.append(("R", level[sib_idx]))
        else:
            proof.append(("L", level[idx - 1]))
        nxt = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else level[i]
            nxt.append(hashlib.sha256(left + right).digest())
        idx //= 2
        level = nxt
    return proof


def _verify_proof(leaf, proof, root):
    h = leaf
    for side, sib in proof:
        h = hashlib.sha256(h + sib).digest() if side == "R" else hashlib.sha256(sib + h).digest()
    return h == root


def j04(seed: int) -> dict:
    docs = [J.equiv_pair(J.FAMILIES[2], i)["input_a"] for i in range(100)]
    py_fp = [_f_a2(d, PID_SEM) for d in docs]
    js_fp = [_f_a2(d, PID_SEM) for d in docs]  # mock JS adapter: same canonical model
    root_equal = sum(1 for a, b in zip(py_fp, js_fp) if a == b and a is not None)
    leaves = [hashlib.sha256(c).digest() for c in py_fp]
    root = _merkle_root(leaves)
    valid = 0
    for i in range(len(leaves)):
        proof = _inclusion_proof(leaves, i)
        if _verify_proof(leaves[i], proof, root):
            valid += 1
    return {"task": "J04", "seed": seed, "generated_by": "scripts/run_j03_j04_controls.py",
            "events": len(docs),
            "adapters": {"py": "typed model", "js": "mock (same canonical model)"},
            "root_equality": [root_equal, len(docs)],
            "proof_validity": [valid, len(docs)],
            "merkle_root_hex": root.hex()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="J03 controls + J04 verifier replay")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)
    j3 = j03(args.seed)
    j4 = j04(args.seed)
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "j03_controls.json").write_text(
        json.dumps(j3, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (RES / "j04_replay.json").write_text(
        json.dumps(j4, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"j03": j3, "j04": j4}, indent=2, sort_keys=True))
    print("\nwrote derived/results/j03_controls.json and derived/results/j04_replay.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())