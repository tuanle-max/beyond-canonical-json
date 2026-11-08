"""J01 - Independent Semantic Holdout (Gate G1, PHASE 1).

Generates the deterministic 330-case holdout (150 equivalent, 150 non-equivalent, 30 ambiguous),
runs the typed pipeline F_Pi on every case, and writes the raw cases plus a summary. The manuscript's
J01 numbers are NOT used here; the summary is whatever this execution yields.

    python3 scripts/gen_j01_holdout.py --seed 42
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
OUT = ROOT / "derived" / "results"


def evaluate(cases):
    """Classify each case under F_Pi and count the J01 metrics."""
    per_family = {}
    failures = collapses = amb_accepted = amb_closed = 0
    enriched = []
    for c in cases:
        fam = c["family"]
        bucket = per_family.setdefault(fam, {"equiv_pairs": 0, "non_equiv_pairs": 0,
                                             "equiv_failures": 0, "unsafe_collapses": 0,
                                             "ambiguous": 0, "ambiguous_accepted": 0})
        fa = J.f_pi(c["input_a"]) if c["input_a"] is not None else None
        fb = J.f_pi(c["input_b"]) if c["input_b"] is not None else None
        row = dict(c)
        row["f_a"] = None if fa is None else J.sha256_hex(fa)
        row["f_b"] = None if fb is None else J.sha256_hex(fb)
        if c["kind"] == "equivalent":
            bucket["equiv_pairs"] += 1
            ok = fa is not None and fb is not None and fa == fb
            if not ok:
                bucket["equiv_failures"] += 1
                failures += 1
            row["verdict"] = "equivalent_ok" if ok else "equivalence_failure"
        elif c["kind"] == "non_equivalent":
            bucket["non_equiv_pairs"] += 1
            ok = fa is not None and fb is not None and fa != fb
            if not ok:
                bucket["unsafe_collapses"] += 1
                collapses += 1
            row["verdict"] = "distinct_ok" if ok else "unsafe_collapse"
        else:  # ambiguous
            bucket["ambiguous"] += 1
            rejected = fa is None
            if rejected:
                amb_closed += 1
            else:
                bucket["ambiguous_accepted"] += 1
                amb_accepted += 1
            row["verdict"] = "fail_closed" if rejected else "ambiguous_accepted"
        enriched.append(row)
    return enriched, per_family, failures, collapses, amb_accepted, amb_closed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="J01 independent semantic holdout")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)
    cases = J.build_j01_cases()
    n_eq = sum(1 for c in cases if c["kind"] == "equivalent")
    n_neq = sum(1 for c in cases if c["kind"] == "non_equivalent")
    n_amb = sum(1 for c in cases if c["kind"] == "ambiguous")
    enriched, per_family, failures, collapses, amb_acc, amb_closed = evaluate(cases)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "j01_cases.json").write_text(
        json.dumps({"seed": args.seed, "generated_by": "scripts/gen_j01_holdout.py",
                    "total_cases": len(enriched), "cases": enriched},
                   indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    summary = {
        "task": "J01",
        "seed": args.seed,
        "generated_by": "scripts/gen_j01_holdout.py",
        "source": "derived/results/j01_cases.json",
        "total_cases": len(enriched),
        "equivalent": n_eq,
        "non_equivalent": n_neq,
        "ambiguous": n_amb,
        "equiv_failures": failures,
        "unsafe_collapses": collapses,
        "ambiguous_accepted": amb_acc,
        "ambiguous_fail_closed": amb_closed,
        "cp_upper_equiv_failures": round(J.cp_upper_one_sided(failures, n_eq), 6),
        "per_family": per_family,
    }
    (OUT / "j01_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=2, sort_keys=True))
    print("\nwrote derived/results/j01_cases.json and derived/results/j01_summary.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())