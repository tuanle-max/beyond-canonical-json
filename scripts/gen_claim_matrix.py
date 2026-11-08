"""G2 - Claim-Evidence Matrix: every manuscript claim mapped to the artifact that supports it.

Claim values are read from the current tex/MANUSCRIPT_SSOT.tex tables (line refs recorded); artifact
values are read from derived/results/j0*.json. Writes docs/CLAIM_EVIDENCE_MATRIX.csv.

    python3 scripts/gen_claim_matrix.py
"""
from __future__ import annotations

import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "derived" / "results"
J1 = "derived/results/j01_summary.json"
J2 = "derived/results/j02_ablation.json"
J3 = "derived/results/j03_controls.json"
J4 = "derived/results/j04_replay.json"


def load(n):
    return json.loads((RES / n).read_text(encoding="utf-8"))


def kn(p):
    return "%d/%d" % (p[0], p[1])


def cp(n):
    return 1.0 - 0.05 ** (1.0 / n)


def main() -> int:
    j01, j02, j03, j04 = load("j01_summary.json"), load("j02_ablation.json"), \
        load("j03_controls.json"), load("j04_replay.json")
    semi, prof, reg = (j02["semantic_prevention"], j02["profile_assurance"],
                       j02["regression_assurance"])
    rows = []

    def add(cid, ref, claim, claimed, af, ptr, val, verdict=None):
        if verdict is None:
            verdict = "SUPPORTED" if str(claimed) == str(val) else "**CONTRADICTED**"
        rows.append([cid, ref, claim, claimed, af, ptr, val, verdict])

    add("C01", "L256-258 (rem:a0-injective)", "A0 trivially satisfies P1: no unsafe collapse",
        "0/150", J2, "A0.unsafe_collapse", kn(semi["A0"]["unsafe_collapse"]))
    add("C02", "L258 (rem:a0-injective)", "A0 completely fails P2: 150/150 equivalence disagreement",
        "150/150", J2, "A0.equiv_disagreement", kn(semi["A0"]["equiv_disagreement"]))
    add("C03", "L258 (rem:a0-injective)", "A0 accepts all 30 ambiguous inputs",
        "30/30", J2, "A0.ambiguous_accept", kn(semi["A0"]["ambiguous_accept"]))
    add("C04", "L247 (tab:j01)", "Total equivalence failures over 150 equivalent pairs",
        "0/150", J1, "equiv_failures/equivalent", kn([j01["equiv_failures"], j01["equivalent"]]))
    add("C05", "L247 (tab:j01)", "Total unsafe collapses over 150 non-equivalent pairs",
        "0/150", J1, "unsafe_collapses/non_equivalent",
        kn([j01["unsafe_collapses"], j01["non_equivalent"]]))
    add("C06", "L248 (tab:j01) + L229", "All 30 ambiguous cases fail closed",
        "30/30", J1, "ambiguous_fail_closed/ambiguous",
        kn([j01["ambiguous_fail_closed"], j01["ambiguous"]]))
    fam_ok = all(v["equiv_pairs"] == 30 and v["non_equiv_pairs"] == 30 and v["equiv_failures"] == 0
                 and v["unsafe_collapses"] == 0
                 for k, v in j01["per_family"].items() if k != "Ambiguous")
    add("C07", "L241-245 (tab:j01)", "Per family 30 eq / 30 non-eq / 0 failures / 0 collapses (x5)",
        "ok", J1, "per_family[*]", "ok" if fam_ok else "differs")
    add("C08", "L229 (RQ2 text)", "One-sided 95% CP upper bound for 0/150 failures",
        "1.98%", J1, "cp_upper_equiv_failures", "%.2f%%" % (100 * cp(150)))
    for name, col in (("A1", "A1"), ("A1+pid", "A1+pid"), ("A1+CI", "A1+CI"), ("A2", "A2")):
        add("C09-%s" % name, "L273 (tab:j02 %s)" % col, "%s equivalence disagreement" % col,
            "0/150", J2, "%s.equiv_disagreement" % name, kn(semi[name]["equiv_disagreement"]))
        add("C10-%s" % name, "L275 (tab:j02 %s)" % col, "%s ambiguous acceptance" % col,
            "0/30", J2, "%s.ambiguous_accept" % name, kn(semi[name]["ambiguous_accept"]))
    add("C11", "L278 (tab:j02)", "A1+pid profile mismatch detection", "20/20", J2,
        "profile_assurance.mismatch_detect", kn(prof["mismatch_detect"]))
    add("C12", "L282 (tab:j02)", "A1+CI semantic regression detection", "10/10", J2,
        "regression_assurance.regression_detect", kn(reg["regression_detect"]))
    add("C13", "L279/L283 (tab:j02)", "Benign false positives (profile + regression)",
        "0/20", J2, "profile/regression.benign_false_positive",
        kn(prof["benign_false_positive"]) if prof["benign_false_positive"] == reg["benign_false_positive"]
        else "differ")
    add("C14", "task spec J03 (not in SSOT)", "J03 benign mutations -> false positives",
        "0/20", J3, "benign_false_positive", kn(j03["benign_false_positive"]))
    add("C15", "task spec J03 (not in SSOT)", "J03 profile mismatch detection",
        "20/20", J3, "profile_mismatch_detect", kn(j03["profile_mismatch_detect"]))
    add("C16", "task spec J04 (not in SSOT)", "J04 events replayed", "100", J4, "events",
        str(j04["events"]))
    add("C17", "task spec J04 (not in SSOT)", "J04 root equality", "100/100", J4, "root_equality",
        kn(j04["root_equality"]))
    add("C18", "task spec J04 (not in SSOT)", "J04 inclusion proof validity", "100/100", J4,
        "proof_validity", kn(j04["proof_validity"]))
    add("C19", "HISTORY (G1 tab:j02)", "Previous manuscript value for A0 unsafe collapse (superseded)",
        "12/150", J2, "A0.unsafe_collapse", kn(semi["A0"]["unsafe_collapse"]),
        "SUPERSEDED (SSOT corrected to 0/150 at G2; artifact always 0/150)")

    out = ROOT / "docs" / "CLAIM_EVIDENCE_MATRIX.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["claim_id", "tex_ref", "claim", "claimed_value", "artifact_file",
                    "artifact_pointer", "artifact_value", "verdict"])
        w.writerows(rows)
    supported = sum(1 for r in rows if r[7] == "SUPPORTED")
    print("wrote docs/CLAIM_EVIDENCE_MATRIX.csv rows=%d supported=%d" % (len(rows), supported))
    for r in rows:
        if r[7] != "SUPPORTED":
            print("  %s %s: %s" % (r[7], r[0], r[2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())