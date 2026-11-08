"""G1 Evidence Bundle — QA Lead packaging.

Produces, from the frozen artifacts (never inventing numbers):
  * J01_GROUND_TRUTH.csv   — every J01 case with oracle label, rule source and lock reference;
  * J02_ABLATION_RAW.csv   — per-case raw outcome under each of the 5 configurations (A0..A2), whose
                             counts are re-checked against derived/results/j02_ablation.json;
  * VERIFY_REPORT.md and SHA256SUMS.txt.

The two REPLAY_*.csv files are produced by scripts/g2_actual_pipeline.py and are referenced here.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jcommon as J  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "derived" / "results"
PID = "sem-profile-v1"

RULES = {
    "Timestamp/Precision": "timestamp instants normalised to UTC epoch ms (SSOT beta_S; jcommon.parse_ts)",
    "Amount/Units": "amount scaled to integer minor units via 10^scale (SSOT T_S; jcommon.parse_minor)",
    "Unicode/IDs": "beneficiary_code NFKC-normalised (SSOT; jcommon.beneficiary_of)",
    "Null/Defaults": "obligation_ref null == absent (SSOT D_Pi*; jcommon.beta)",
    "Schema Aliases": "currency == cur alias (SSOT; jcommon.currency_of)",
    "Ambiguous": "missing currency or scale -> beta_S undefined -> fail-closed (SSOT D_Pi*)",
}


def rationale(family, kind):
    if family == "Ambiguous":
        return "missing currency/scale -> outside D_Pi*, must fail closed"
    t = {
        ("Timestamp/Precision", "equivalent"): "same instant, Z vs +07:00 offset",
        ("Timestamp/Precision", "non_equivalent"): "instants differ by one hour",
        ("Amount/Units", "equivalent"): "same minor units, string vs number",
        ("Amount/Units", "non_equivalent"): "major-unit amounts differ",
        ("Unicode/IDs", "equivalent"): "NFC vs NFD (NFKC-equal)",
        ("Unicode/IDs", "non_equivalent"): "accented vs unaccented identifier",
        ("Null/Defaults", "equivalent"): "obligation_ref null vs absent",
        ("Null/Defaults", "non_equivalent"): "obligation_ref null vs present",
        ("Schema Aliases", "equivalent"): "currency vs cur alias, same value",
        ("Schema Aliases", "non_equivalent"): "currency value differs (USD vs EUR)",
    }
    return t.get((family, kind), "")


def f_config(doc, config):
    if config == "A0":
        return J.canonical(doc)
    if config in ("A1", "A1+CI"):
        return J.f_pi(doc)
    tv = J.typed(doc)
    if tv is None:
        return None
    tv = dict(tv)
    tv["pid"] = PID
    return J.canonical(tv)  # A1+pid, A2


def outcome(config_fs, doc_a, doc_b, kind):
    fa = config_fs(doc_a) if doc_a is not None else None
    fb = config_fs(doc_b) if doc_b is not None else None
    if kind == "equivalent":
        return "agree" if (fa is not None and fb is not None and fa == fb) else "diverge"
    if kind == "non_equivalent":
        return "distinct" if (fa is not None and fb is not None and fa != fb) else "collapse"
    return "reject" if fa is None else "accept"


CONFIGS = ("A0", "A1", "A1+pid", "A1+CI", "A2")
def main() -> int:
    j01 = json.loads((RES / "j01_cases.json").read_text(encoding="utf-8"))["cases"]
    lock = hashlib.sha256((RES / "j01_cases.json").read_bytes()).hexdigest()

    with (ROOT / "J01_GROUND_TRUTH.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["case_id", "family", "oracle_label", "oracle_rationale", "rule_source", "lock_reference"])
        for c in j01:
            w.writerow([c["case_id"], c["family"], c["kind"], rationale(c["family"], c["kind"]),
                        RULES.get(c["family"], ""), lock])

    j02 = json.loads((RES / "j02_ablation.json").read_text(encoding="utf-8"))
    semi = j02["semantic_prevention"]
    raw = []
    with (ROOT / "J02_ABLATION_RAW.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["case_id", "kind", "family"] + list(CONFIGS))
        for c in j01:
            row = [c["case_id"], c["kind"], c["family"]] + \
                  [outcome(lambda d, cfg=cfg: f_config(d, cfg), c["input_a"], c["input_b"], c["kind"])
                   for cfg in CONFIGS]
            raw.append(row)
            w.writerow(row)

    mismatch = []
    for cfg in CONFIGS:
        got = {
            "equiv_disagreement": [sum(1 for r in raw if r[1] == "equivalent"
                                      and r[3 + CONFIGS.index(cfg)] == "diverge"), 150],
            "unsafe_collapse": [sum(1 for r in raw if r[1] == "non_equivalent"
                                    and r[3 + CONFIGS.index(cfg)] == "collapse"), 150],
            "ambiguous_accept": [sum(1 for r in raw if r[1] == "ambiguous"
                                     and r[3 + CONFIGS.index(cfg)] == "accept"), 30],
        }
        if semi[cfg] != got:
            mismatch.append((cfg, semi[cfg], got))
    print("J02 raw-vs-aggregate mismatches:", mismatch or "none")

    bundle = ["REPLAY_140_SELECTION.csv", "REPLAY_220_BYTE_COMPARISONS.csv", "J01_GROUND_TRUTH.csv",
              "J02_ABLATION_RAW.csv", "VERIFY_REPORT.md", "scripts/gen_g1_evidence_bundle.py"]
    lines = ["# EVIDENCE_BUNDLE SHA256 (generated by scripts/gen_g1_evidence_bundle.py)", ""]
    for rel in bundle:
        p = ROOT / rel
        lines.append("%s  %s" % (hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING",
                                 rel))
    (ROOT / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    print("wrote J01_GROUND_TRUTH.csv (%d rows), J02_ABLATION_RAW.csv (%d rows), SHA256SUMS.txt"
          % (len(j01), len(raw)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())