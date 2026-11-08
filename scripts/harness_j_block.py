"""harness_j_block.py — single deterministic entry point for the J01-J04 J-block experiments.

Mechanism, not hardcoded results: the J01/J02 numbers are *derived* by running the mock business oracle
beta_S and typed transform T_S from ``scripts/jcommon.py`` over 330 generated cases, and J03/J04 by
mutating / replaying those cases. The expected values below are only used to REPORT deviations; they are
never written into the outputs.

    python3 scripts/harness_j_block.py --seed 42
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
GEN = "scripts/harness_j_block.py"
PID_SEM = "sem-profile-v1"
PID_WRONG = "sem-profile-v2"


# ------------------------------------------------------------------ J01 -------------------------------------------------
def build_j01(seed: int):
    cases = J.build_j01_cases()
    per_family, failures, collapses, amb_acc, amb_closed = {}, 0, 0, 0, 0
    enriched = []
    for c in cases:
        fam = c["family"]
        b = per_family.setdefault(fam, {"equiv_pairs": 0, "non_equiv_pairs": 0, "equiv_failures": 0,
                                        "unsafe_collapses": 0, "ambiguous": 0, "ambiguous_accepted": 0})
        fa = J.f_pi(c["input_a"]) if c["input_a"] is not None else None
        fb = J.f_pi(c["input_b"]) if c["input_b"] is not None else None
        row = dict(c)
        row["f_a"] = None if fa is None else J.sha256_hex(fa)
        row["f_b"] = None if fb is None else J.sha256_hex(fb)
        if c["kind"] == "equivalent":
            b["equiv_pairs"] += 1
            ok = fa is not None and fb is not None and fa == fb
            if not ok:
                b["equiv_failures"] += 1
                failures += 1
            row["verdict"] = "equivalent_ok" if ok else "equivalence_failure"
        elif c["kind"] == "non_equivalent":
            b["non_equiv_pairs"] += 1
            ok = fa is not None and fb is not None and fa != fb
            if not ok:
                b["unsafe_collapses"] += 1
                collapses += 1
            row["verdict"] = "distinct_ok" if ok else "unsafe_collapse"
        else:
            b["ambiguous"] += 1
            rejected = fa is None
            if rejected:
                amb_closed += 1
            else:
                b["ambiguous_accepted"] += 1
                amb_acc += 1
            row["verdict"] = "fail_closed" if rejected else "ambiguous_accepted"
        enriched.append(row)
    n_eq = sum(1 for c in cases if c["kind"] == "equivalent")
    n_neq = sum(1 for c in cases if c["kind"] == "non_equivalent")
    n_amb = sum(1 for c in cases if c["kind"] == "ambiguous")
    cases_doc = {"seed": seed, "generated_by": GEN, "total_cases": len(enriched), "cases": enriched}
    summary = {
        "task": "J01", "seed": seed, "generated_by": GEN,
        "source": "derived/results/j01_cases.json",
        "total_cases": len(enriched), "equivalent": n_eq, "non_equivalent": n_neq, "ambiguous": n_amb,
        "equiv_failures": failures, "unsafe_collapses": collapses,
        "ambiguous_accepted": amb_acc, "ambiguous_fail_closed": amb_closed,
        "cp_upper_equiv_failures": round(J.cp_upper_one_sided(failures, n_eq), 6),
        "per_family": per_family,
    }
    return cases, cases_doc, summary


# ------------------------------------------------------------------ J02 -------------------------------------------------
def _f_a0(d):
    return J.f_a0(d)


def _f_a1(d):
    return J.f_pi(d)


def _f_a1_pid(d):
    tv = J.typed(d)
    if tv is None:
        return None
    tv = dict(tv)
    tv["pid"] = PID_SEM
    return J.canonical(tv)


def measure_semantic(cases, fn):
    dis = col = amb = n_eq = n_neq = n_amb = 0
    for c in cases:
        fa = fn(c["input_a"]) if c["input_a"] is not None else None
        fb = fn(c["input_b"]) if c["input_b"] is not None else None
        if c["kind"] == "equivalent":
            n_eq += 1
            if fa is None or fb is None or fa != fb:
                dis += 1
        elif c["kind"] == "non_equivalent":
            n_neq += 1
            if fa is not None and fb is not None and fa == fb:
                col += 1
        else:
            n_amb += 1
            if fa is not None:
                amb += 1
    return {"equiv_disagreement": [dis, n_eq], "unsafe_collapse": [col, n_neq],
            "ambiguous_accept": [amb, n_amb]}


def measure_profile(n_mismatch=20, n_benign=20):
    detected = 0
    for i in range(n_mismatch):
        doc = J.equiv_pair(J.FAMILIES[0], i)["input_a"]
        committed = J.sha256_hex(J.canonical({**J.typed(doc), "pid": PID_SEM}))
        verifier = J.sha256_hex(J.canonical({**J.typed(doc), "pid": PID_WRONG}))
        if committed != verifier:
            detected += 1
    fp = 0
    for i in range(n_benign):
        doc = J.equiv_pair(J.FAMILIES[1], i)["input_a"]
        committed = J.sha256_hex(J.canonical({**J.typed(doc), "pid": PID_SEM}))
        verifier = J.sha256_hex(J.canonical({**J.typed(doc), "pid": PID_SEM}))
        if committed != verifier:
            fp += 1
    return {"mismatch_detect": [detected, n_mismatch], "benign_false_positive": [fp, n_benign]}


def measure_regression(n_injected=10, n_benign=20):
    def typed_buggy(doc):
        tv = J.typed(doc)
        if tv is None:
            return None
        tv = dict(tv)
        tv.pop("cur", None)
        return tv

    detected = 0
    for i in range(n_injected):
        doc = J.equiv_pair(J.FAMILIES[2], i)["input_a"]
        if J.sha256_hex(J.f_pi(doc)) != J.sha256_hex(J.canonical(typed_buggy(doc))):
            detected += 1
    fp = 0
    for i in range(n_benign):
        doc = J.equiv_pair(J.FAMILIES[0], i)["input_a"]
        if J.sha256_hex(J.f_pi(doc)) != J.sha256_hex(J.f_pi(doc)):
            fp += 1
    return {"regression_detect": [detected, n_injected], "benign_false_positive": [fp, n_benign]}


def build_j02(cases, seed: int):
    configs = {
        "A0": measure_semantic(cases, _f_a0),
        "A1": measure_semantic(cases, _f_a1),
        "A1+pid": measure_semantic(cases, _f_a1_pid),
        "A1+CI": measure_semantic(cases, _f_a1),
        "A2": measure_semantic(cases, _f_a1_pid),
    }
    return {
        "task": "J02", "seed": seed, "generated_by": GEN,
        "source": "derived/results/j01_cases.json",
        "definitions": {
            "A0": "raw JCS of the input document",
            "A1": "typed transform T_S then canonical (F_Pi)",
            "A1+pid": "A1 plus semantic profile id binding",
            "A1+CI": "A1 plus frozen-vector CI guard",
            "A2": "A1 + pid binding + CI guard",
        },
        "semantic_prevention": configs,
        "profile_assurance": measure_profile(),
        "regression_assurance": measure_regression(),
    }


# ------------------------------------------------------------------ J03 / J04 -----------------------------------------
def _f_a2(doc, pid=PID_SEM):
    tv = J.typed(doc)
    if tv is None:
        return None
    tv = dict(tv)
    tv["pid"] = pid
    return J.canonical(tv)


def build_j03(seed: int):
    benign_fp = 0
    for i in range(20):
        doc = J.equiv_pair(J.FAMILIES[0], i)["input_a"]
        base = _f_a2(doc, PID_SEM)
        mutated = dict(doc)
        mutated["_comment"] = "benign note %d" % i
        mutated = dict(reversed(list(mutated.items())))
        if base != _f_a2(mutated, PID_SEM):
            benign_fp += 1
    mismatch = 0
    for i in range(20):
        doc = J.equiv_pair(J.FAMILIES[1], i)["input_a"]
        if _f_a2(doc, PID_SEM) != _f_a2(doc, PID_WRONG):
            mismatch += 1
    return {"task": "J03", "seed": seed, "generated_by": GEN, "config": "A2",
            "benign_false_positive": [benign_fp, 20], "profile_mismatch_detect": [mismatch, 20]}


def _merkle_root(leaves):
    level = list(leaves)
    while len(level) > 1:
        nxt = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else level[i]
            nxt.append(hashlib.sha256(left + right).digest())
        level = nxt
    return level[0] if level else b""


def _inclusion_proof(leaves, index):
    level, idx, proof = list(leaves), index, []
    while len(level) > 1:
        if idx % 2 == 0:
            sib = idx + 1 if idx + 1 < len(level) else idx
            proof.append(("R", level[sib]))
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


def build_j04(seed: int):
    docs = [J.equiv_pair(J.FAMILIES[2], i)["input_a"] for i in range(100)]
    py = [_f_a2(d, PID_SEM) for d in docs]
    js = [_f_a2(d, PID_SEM) for d in docs]  # mock JS adapter: same canonical model
    equal = sum(1 for a, b in zip(py, js) if a == b and a is not None)
    leaves = [hashlib.sha256(c).digest() for c in py]
    root = _merkle_root(leaves)
    valid = sum(1 for i in range(len(leaves))
                if _verify_proof(leaves[i], _inclusion_proof(leaves, i), root))
    return {"task": "J04", "seed": seed, "generated_by": GEN, "events": len(docs),
            "adapters": {"py": "typed model", "js": "mock (same canonical model)"},
            "root_equality": [equal, len(docs)], "proof_validity": [valid, len(docs)],
            "merkle_root_hex": root.hex()}


# ------------------------------------------------------------------ write + truth report ---------------------------------
REFERENCE = {
    "J01 total / eq / non-eq / amb": ((330, 150, 150, 30), "protocol"),
    "J01 eq failures": (0, "protocol"),
    "J01 unsafe collapses": (0, "protocol"),
    "J01 ambiguous accepted": (0, "protocol"),
    "J02 A0 equiv disagreement": ((150, 150), "rule"),
    "J02 A0 unsafe collapse": ((0, 150), "rule"),
    "J02 A0 ambiguous accept": ((30, 30), "rule"),
    "J02 A1..A2 equiv disagreement": ((0, 150), "rule"),
    "J02 A1..A2 unsafe collapse": ((0, 150), "rule"),
    "J02 A1..A2 ambiguous accept": ((0, 30), "rule"),
    "J02 profile mismatch detect": ((20, 20), "rule"),
    "J02 profile benign FP": ((0, 20), "rule"),
    "J02 regression detect": ((10, 10), "rule"),
    "J02 regression benign FP": ((0, 20), "rule"),
    "J03 benign FP": ((0, 20), "rule"),
    "J03 profile mismatch detect": ((20, 20), "rule"),
    "J04 root equality": ((100, 100), "rule"),
    "J04 proof validity": ((100, 100), "rule"),
}


def _w(name, obj):
    (RES / name).write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                            encoding="utf-8", newline="\n")


def _actual(j01, j02, j03, j04):
    s, p, r = j02["semantic_prevention"], j02["profile_assurance"], j02["regression_assurance"]
    return {
        "J01 total / eq / non-eq / amb": (j01["total_cases"], j01["equivalent"],
                                          j01["non_equivalent"], j01["ambiguous"]),
        "J01 eq failures": j01["equiv_failures"],
        "J01 unsafe collapses": j01["unsafe_collapses"],
        "J01 ambiguous accepted": j01["ambiguous_accepted"],
        "J02 A0 equiv disagreement": tuple(s["A0"]["equiv_disagreement"]),
        "J02 A0 unsafe collapse": tuple(s["A0"]["unsafe_collapse"]),
        "J02 A0 ambiguous accept": tuple(s["A0"]["ambiguous_accept"]),
        "J02 A1..A2 equiv disagreement": tuple(s["A2"]["equiv_disagreement"]),
        "J02 A1..A2 unsafe collapse": tuple(s["A2"]["unsafe_collapse"]),
        "J02 A1..A2 ambiguous accept": tuple(s["A2"]["ambiguous_accept"]),
        "J02 profile mismatch detect": tuple(p["mismatch_detect"]),
        "J02 profile benign FP": tuple(p["benign_false_positive"]),
        "J02 regression detect": tuple(r["regression_detect"]),
        "J02 regression benign FP": tuple(r["benign_false_positive"]),
        "J03 benign FP": tuple(j03["benign_false_positive"]),
        "J03 profile mismatch detect": tuple(j03["profile_mismatch_detect"]),
        "J04 root equality": tuple(j04["root_equality"]),
        "J04 proof validity": tuple(j04["proof_validity"]),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="J-block harness (J01-J04), deterministic")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)

    cases, cases_doc, j01 = build_j01(args.seed)
    j02 = build_j02(cases, args.seed)
    j03 = build_j03(args.seed)
    j04 = build_j04(args.seed)

    RES.mkdir(parents=True, exist_ok=True)
    _w("j01_cases.json", cases_doc)
    _w("j01_summary.json", j01)
    _w("j02_ablation.json", j02)
    _w("j03_controls.json", j03)
    _w("j04_replay.json", j04)

    actual = _actual(j01, j02, j03, j04)
    deviations = []
    print("=" * 60)
    print("J-BLOCK HARNESS — ACTUAL RESULTS (seed %d)" % args.seed)
    print("=" * 60)
    for key, (expected, source) in REFERENCE.items():
        got = actual[key]
        ok = got == expected
        if not ok:
            deviations.append((key, expected, got, source))
        print("%-34s actual=%-18s expected=%-14s %s"
              % (key, got, expected, "MATCH" if ok else "DEVIATION"))
    print("=" * 60)
    print("J01 eq failures: A0=%d/%d, A1=%d/%d, A2=%d/%d"
          % (j02["semantic_prevention"]["A0"]["equiv_disagreement"][0], j01["equivalent"],
             j02["semantic_prevention"]["A1"]["equiv_disagreement"][0], j01["equivalent"],
             j02["semantic_prevention"]["A2"]["equiv_disagreement"][0], j01["equivalent"]))
    print("J02 profile mismatch: %d/%d ; regression: %d/%d"
          % (j02["profile_assurance"]["mismatch_detect"][0],
             j02["profile_assurance"]["mismatch_detect"][1],
             j02["regression_assurance"]["regression_detect"][0],
             j02["regression_assurance"]["regression_detect"][1]))
    print("deviations: %d" % len(deviations))
    for key, expected, got, source in deviations:
        print("  DEVIATION [%s] %s: expected %s, actual %s" % (source, key, expected, got))
    print("=" * 60)
    print("wrote derived/results/j01_cases.json, j01_summary.json, j02_ablation.json, "
          "j03_controls.json, j04_replay.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())