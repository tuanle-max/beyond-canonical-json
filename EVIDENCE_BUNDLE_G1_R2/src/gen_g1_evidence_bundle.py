"""Bundle generator — regenerates J01_GROUND_TRUTH.csv and J02_ABLATION_RAW.csv from fixtures/."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jcommon as J  # noqa: E402

B = pathlib.Path(__file__).resolve().parents[1]
FIX = B / "fixtures"
PID = "sem-profile-v1"
RULES = {
    "Timestamp/Precision": "timestamp instants normalised to UTC epoch ms (SSOT beta_S; jcommon.parse_ts)",
    "Amount/Units": "amount scaled to integer minor units via 10^scale (SSOT T_S; jcommon.parse_minor)",
    "Unicode/IDs": "beneficiary_code NFKC-normalised (SSOT; jcommon.beneficiary_of)",
    "Null/Defaults": "obligation_ref null == absent (SSOT D_Pi*; jcommon.beta)",
    "Schema Aliases": "currency == cur alias (SSOT; jcommon.currency_of)",
    "Ambiguous": "missing currency or scale -> beta_S undefined -> fail-closed (SSOT D_Pi*)",
}
RAT = {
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
    ("Ambiguous", "ambiguous"): "missing currency/scale -> outside D_Pi*, must fail closed",
}
CONFIGS = ("A0", "A1", "A1+pid", "A1+CI", "A2")


def f_config(d, cfg):
    if cfg == "A0":
        return J.canonical(d)
    if cfg in ("A1", "A1+CI"):
        return J.f_pi(d)
    tv = J.typed(d)
    if tv is None:
        return None
    tv = dict(tv); tv["pid"] = PID
    return J.canonical(tv)


def main() -> int:
    j01 = json.loads((FIX / "j01_cases.json").read_text(encoding="utf-8"))["cases"]
    j02 = json.loads((FIX / "j02_ablation.json").read_text(encoding="utf-8"))
    semi = j02["semantic_prevention"]
    lock = hashlib.sha256((FIX / "j01_cases.json").read_bytes()).hexdigest()

    with (B / "J01_GROUND_TRUTH.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["case_id", "family", "oracle_label", "oracle_rationale", "rule_source", "lock_reference"])
        for c in j01:
            w.writerow([c["case_id"], c["family"], c["kind"], RAT.get((c["family"], c["kind"]), ""),
                        RULES.get(c["family"], ""), lock])

    raw = []
    with (B / "J02_ABLATION_RAW.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["case_id", "kind", "family"] + list(CONFIGS))
        for c in j01:
            row = [c["case_id"], c["kind"], c["family"]] + \
                  [out_for_config(c, cfg) for cfg in CONFIGS]
            raw.append(row); w.writerow(row)

    bad = []
    for cfg in CONFIGS:
        got = {"equiv_disagreement": [sum(1 for r in raw if r[1] == "equivalent"
                                          and r[3 + CONFIGS.index(cfg)] == "diverge"), 150],
               "unsafe_collapse": [sum(1 for r in raw if r[1] == "non_equivalent"
                                       and r[3 + CONFIGS.index(cfg)] == "collapse"), 150],
               "ambiguous_accept": [sum(1 for r in raw if r[1] == "ambiguous"
                                        and r[3 + CONFIGS.index(cfg)] == "accept"), 30]}
        if semi[cfg] != got:
            bad.append((cfg, semi[cfg], got))
    print("raw-vs-aggregate mismatches:", bad or "none")
    for rel in ("J01_GROUND_TRUTH.csv", "J02_ABLATION_RAW.csv"):
        print("%s  %s" % (hashlib.sha256((B / rel).read_bytes()).hexdigest(), rel))
    return 0


def out_for_config(c, cfg):
    fn = lambda d: f_config(d, cfg)
    a, b, kind = c["input_a"], c["input_b"], c["kind"]
    fa = fn(a) if a is not None else None
    fb = fn(b) if b is not None else None
    if kind == "equivalent":
        return "agree" if (fa is not None and fb is not None and fa == fb) else "diverge"
    if kind == "non_equivalent":
        return "distinct" if (fa is not None and fb is not None and fa != fb) else "collapse"
    return "reject" if fa is None else "accept"


if __name__ == "__main__":
    raise SystemExit(main())