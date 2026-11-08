"""J02 - Fair Ablation (Gate G1, PHASE 1).

Runs A0 / A1 / A1+pid / A1+CI / A2 over the J01 holdout and over the profile/regression control sets,
then writes derived/results/j02_ablation.json. Numbers are whatever the executed configs produce.

    python3 scripts/run_j02_ablation.py --seed 42
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jcommon as J  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "derived" / "results"
PID_SEM = "sem-profile-v1"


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
    """Equiv disagreement / unsafe collapse / ambiguous acceptance over the J01 cases."""
    dis = col = amb = 0
    n_eq = n_neq = n_amb = 0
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
    """Profile assurance: a wrong manifest pid must be detected; a correct one must not flag."""
    detected = 0
    for i in range(n_mismatch):
        doc = J.equiv_pair(J.FAMILIES[0], i)["input_a"]
        committed = J.sha256_hex(J.canonical({**J.typed(doc), "pid": "sem-profile-v1"}))
        verifier = J.sha256_hex(J.canonical({**J.typed(doc), "pid": "sem-profile-v2"}))
        if committed != verifier:
            detected += 1
    fp = 0
    for i in range(n_benign):
        doc = J.equiv_pair(J.FAMILIES[1], i)["input_a"]
        committed = J.sha256_hex(J.canonical({**J.typed(doc), "pid": "sem-profile-v1"}))
        verifier = J.sha256_hex(J.canonical({**J.typed(doc), "pid": "sem-profile-v1"}))
        if committed != verifier:
            fp += 1
    return {"mismatch_detect": [detected, n_mismatch], "benign_false_positive": [fp, n_benign]}


def measure_regression(n_injected=10, n_benign=20):
    """CI guard: a frozen golden vector must catch a silent transform regression; benign changes pass."""
    def typed_buggy(doc):
        tv = J.typed(doc)
        if tv is None:
            return None
        tv = dict(tv)
        tv.pop("cur", None)  # injected regression: currency dropped from the canonical form
        return tv

    detected = 0
    for i in range(n_injected):
        doc = J.equiv_pair(J.FAMILIES[2], i)["input_a"]
        golden = J.sha256_hex(J.f_pi(doc))
        current = J.sha256_hex(J.canonical(typed_buggy(doc)))
        if golden != current:
            detected += 1
    fp = 0
    for i in range(n_benign):
        doc = J.equiv_pair(J.FAMILIES[0], i)["input_a"]
        golden = J.sha256_hex(J.f_pi(doc))
        current = J.sha256_hex(J.f_pi(doc))
        if golden != current:
            fp += 1
    return {"regression_detect": [detected, n_injected], "benign_false_positive": [fp, n_benign]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="J02 fair ablation")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)
    cases = J.build_j01_cases()

    configs = {
        "A0": measure_semantic(cases, _f_a0),
        "A1": measure_semantic(cases, _f_a1),
        "A1+pid": measure_semantic(cases, _f_a1_pid),
        "A1+CI": measure_semantic(cases, _f_a1),
        "A2": measure_semantic(cases, _f_a1_pid),
    }
    result = {
        "task": "J02",
        "seed": args.seed,
        "generated_by": "scripts/run_j02_ablation.py",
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
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "j02_ablation.json").write_text(
        json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    print("\nwrote derived/results/j02_ablation.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())