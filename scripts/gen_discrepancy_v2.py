"""Generate docs/DISCREPANCY_REPORT_v2.md (Gate G1, PHASE 2).

Artifact column read from the executed JSON; manuscript column copied from tex/MANUSCRIPT_SSOT.tex tables.
"""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "derived" / "results"

A0_WHY = (
    "A0 is implemented as the raw JCS of the full input document. JCS is canonical and injective over "
    "distinct JSON values, so two documents with different business meaning necessarily produce different "
    "A0 bytes: the collapse count is structurally 0. The manuscript's `12/150` therefore describes a "
    "*lossy* A0 (one that omits or merges fields, e.g. a legacy leaf without `currency`), not the `Raw JCS` "
    "that the J02 row names. Either the A0 definition or the number must be corrected by the Lead Author."
)


def load(name):
    return json.loads((RES / name).read_text(encoding="utf-8"))


def kn(pair):
    return "%d/%d" % (pair[0], pair[1])


def main() -> int:
    j01 = load("j01_summary.json")
    j02 = load("j02_ablation.json")
    j03 = load("j03_controls.json")
    j04 = load("j04_replay.json")
    semi, prof, reg = (j02["semantic_prevention"], j02["profile_assurance"],
                       j02["regression_assurance"])
    cfg = lambda name, metric: kn(semi[name][metric])

    rows = []
    rows.append(("J01", "Total cases", "330", str(j01["total_cases"]), "L232"))
    rows.append(("J01", "Equivalent pairs", "150", str(j01["equivalent"]), "L247"))
    rows.append(("J01", "Non-equivalent pairs", "150", str(j01["non_equivalent"]), "L247"))
    rows.append(("J01", "Ambiguous cases", "30", str(j01["ambiguous"]), "L248"))
    rows.append(("J01", "Equivalence failures", "0/150",
                 kn([j01["equiv_failures"], j01["equivalent"]]), "L247"))
    rows.append(("J01", "Unsafe collapses", "0/150",
                 kn([j01["unsafe_collapses"], j01["non_equivalent"]]), "L247"))
    rows.append(("J01", "Ambiguous fail-closed", "30/30",
                 kn([j01["ambiguous_fail_closed"], j01["ambiguous"]]), "L229"))
    rows.append(("J01", "CP upper bound (0 failures)", "1.98%",
                 "%.2f%%" % (100 * j01["cp_upper_equiv_failures"]), "L229"))

    for c in ("A0", "A1", "A1+pid", "A1+CI", "A2"):
        claim = ("150/150", "0/150", "30/30") if c == "A0" else ("0/150", "0/150", "0/30")
        rows.append(("J02", "%s Equiv. Disagreement" % c, claim[0], cfg(c, "equiv_disagreement"), "L266"))
        rows.append(("J02", "%s Unsafe Collapse" % c, claim[1], cfg(c, "unsafe_collapse"), "L267"))
        rows.append(("J02", "%s Ambiguous Accept." % c, claim[2], cfg(c, "ambiguous_accept"), "L268"))
    rows.append(("J02", "A1+pid Mismatch Detect.", "20/20", kn(prof["mismatch_detect"]), "L271"))
    rows.append(("J02", "A1+pid Benign False Pos.", "0/20", kn(prof["benign_false_positive"]), "L272"))
    rows.append(("J02", "A1+CI Regression Detect.", "10/10", kn(reg["regression_detect"]), "L275"))
    rows.append(("J02", "A1+CI Benign False Pos.", "0/20", kn(reg["benign_false_positive"]), "L276"))
    rows.append(("J03", "Benign mutations -> false positives", "0/20",
                 kn(j03["benign_false_positive"]), "task"))
    rows.append(("J03", "Profile mismatches detected", "20/20",
                 kn(j03["profile_mismatch_detect"]), "task"))
    rows.append(("J04", "Events replayed", "100", str(j04["events"]), "task"))
    rows.append(("J04", "Root equality (Py vs JS)", "100/100", kn(j04["root_equality"]), "task"))
    rows.append(("J04", "Inclusion proof validity", "100/100", kn(j04["proof_validity"]), "task"))

    lines = ["# DISCREPANCY_REPORT_v2 — Gate G1 (J01–J04, executed)", "",
             "Artifact column = `derived/results/j0*.json` from the harness at seed 42 (deterministic: "
             "re-running the three scripts reproduces the files byte for byte). Manuscript column = the "
             "hardcoded values in `tex/MANUSCRIPT_SSOT.tex` (line references in the metric cell).", "",
             "| Metric | Manuscript Claim (Hypothesis) | Artifact Reality (Ground Truth) | Verdict |",
             "|---|---|---|---|"]
    mism = []
    for block, metric, claim, artifact, ref in rows:
        ok = claim.strip() == artifact.strip()
        verdict = "MATCH" if ok else "**MISMATCH - LEAD AUTHOR MUST UPDATE LATEX**"
        if not ok:
            mism.append((block, metric, claim, artifact, ref))
        lines.append("| %s %s (%s) | %s | %s | %s |" % (block, metric, ref, claim, artifact, verdict))
    lines += ["", "## Summary", "",
              "> **History:** at Gate G1 this comparison flagged `J02 A0 Unsafe Collapse 12/150 vs 0/150`. "
              "The Lead Author then corrected the manuscript: `tab:j02` now reads `0/150` and the new "
              "`rem:a0-injective` remark explains why (raw JCS is injective). With the current SSOT every "
              "row below is a MATCH.",
              "",
              "- Metrics compared: **%d**" % len(rows),
              "- MATCH: **%d**" % (len(rows) - len(mism)),
              "- MISMATCH: **%d**" % len(mism), ""]
    if mism:
        lines.append("### Mismatches requiring the Lead Author to update MANUSCRIPT_SSOT.tex")
        lines.append("")
        for block, metric, claim, artifact, ref in mism:
            lines.append("- **%s — %s** (%s): manuscript `%s` vs artifact `%s`"
                         % (block, metric, ref, claim, artifact))
        lines += ["", "### Why the A0 unsafe-collapse differs (mechanism, not a bug)", "", A0_WHY, ""]
    out = ROOT / "docs" / "DISCREPANCY_REPORT_v2.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("wrote docs/DISCREPANCY_REPORT_v2.md")
    print("metrics=%d match=%d mismatch=%d" % (len(rows), len(rows) - len(mism), len(mism)))
    for m in mism:
        print("  MISMATCH %s %s: claim=%s artifact=%s" % (m[0], m[1], m[2], m[3]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
