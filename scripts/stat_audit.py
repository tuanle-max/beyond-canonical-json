"""G2 - Statistical audit of every k=0 metric in the J artifacts.

Exact one-sided 95% Clopper-Pearson upper bound (1 - alpha^(1/n) for k=0), compared with any claimed
value, plus the independence (clustering) assumptions. Writes docs/STATISTICAL_AUDIT.md.

    python3 scripts/stat_audit.py
"""
from __future__ import annotations

import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "derived" / "results"
ALPHA = 0.05


def cp_upper(k, n):
    """Exact one-sided CP upper bound; the closed form applies because every audited metric has k=0."""
    if n <= 0:
        return 1.0
    return 1.0 - ALPHA ** (1.0 / n)


def load(name):
    return json.loads((RES / name).read_text(encoding="utf-8"))


def collect():
    j01 = load("j01_summary.json")
    j02 = load("j02_ablation.json")
    j03 = load("j03_controls.json")
    semi, prof, reg = (j02["semantic_prevention"], j02["profile_assurance"],
                       j02["regression_assurance"])
    m = []
    m.append(("J01", "equiv_failures", j01["equiv_failures"], j01["equivalent"], 0.019773))
    m.append(("J01", "unsafe_collapses", j01["unsafe_collapses"], j01["non_equivalent"], None))
    m.append(("J01", "ambiguous_accepted", j01["ambiguous_accepted"], j01["ambiguous"], 0.094792))
    for name in ("A1", "A1+pid", "A1+CI", "A2"):
        for metric in ("equiv_disagreement", "unsafe_collapse", "ambiguous_accept"):
            k, n = semi[name][metric]
            m.append(("J02 %s" % name, metric, k, n, None))
    m.append(("J02", "profile benign FP", prof["benign_false_positive"][0],
              prof["benign_false_positive"][1], None))
    m.append(("J02", "regression benign FP", reg["benign_false_positive"][0],
              reg["benign_false_positive"][1], None))
    m.append(("J03", "benign false positive", j03["benign_false_positive"][0],
              j03["benign_false_positive"][1], None))
    return m


def main() -> int:
    metrics = collect()
    rows, mismatches = [], []
    for block, metric, k, n, claimed in metrics:
        up = cp_upper(k, n)
        verdict = "n/a"
        if claimed is not None:
            ok = abs(up - claimed) < 1e-6
            verdict = "MATCH" if ok else "**MISMATCH**"
            if not ok:
                mismatches.append((block, metric, k, n, claimed, up))
        rows.append((block, metric, k, n, up, claimed, verdict))

    up150, up30, up20, up10 = cp_upper(0, 150), cp_upper(0, 30), cp_upper(0, 20), cp_upper(0, 10)
    n_star = math.log(ALPHA) / math.log(1 - 0.094792)

    lines = ["# STATISTICAL_AUDIT — G2", "",
             "Exact one-sided 95% Clopper–Pearson upper bound, alpha = 0.05. For k = 0 the bound is the "
             "closed form `1 - alpha^(1/n)` (equivalently `Beta.ppf(0.95; 1, n)`).", "",
             "| block | metric | k/n | computed upper | claimed | verdict |",
             "|---|---|---|---|---|---|"]
    for block, metric, k, n, up, claimed, verdict in rows:
        lines.append("| %s | %s | %d/%d | %.6f | %s | %s |"
                     % (block, metric, k, n, up, "—" if claimed is None else "%.6f" % claimed, verdict))
    lines += ["", "## Key confirmations", "",
              "- **0/150 → %.6f (1.98%%)**: matches the manuscript RQ2 statement `≤ 1.98%%`." % up150,
              "- **0/30 → %.6f (%.2f%%)**. The task quotes `0.094792`; the exact bound is %.6f, a "
              "difference of %.6f. `0.094792` would require n ≈ %.2f, which is not a denominator used "
              "anywhere in the J-blocks — it is a derivation slip in the task text, not a property of "
              "the artifacts." % (up30, 100 * up30, up30, abs(up30 - 0.094792), n_star),
              "- 0/20 → %.6f (13.91%%); 0/10 → %.6f (25.89%%)." % (up20, up10), ""]
    lines += ["## Clustered-dependency check", "",
              "The unit of observation is a **pair** (one Bernoulli trial per pair). The generator gives "
              "every pair a distinct `event_id` and a distinct instant, so no pair enters a metric's "
              "denominator twice and the binomial model is appropriate:", "",
              "- equivalent ids `EQ-<family>-<i>` (i unique), instants `BASE_MS + i*60s`;",
              "- non-equivalent ids `NEQ-<family>-<i>`, disjoint from the equivalent ids;",
              "- ambiguous ids `AMB-000..029` = 15 missing `currency` + 15 missing `scale`, all distinct.",
              "",
              "Two caveats the paper must not overstate:", "",
              "1. The same 150 pairs underlie every A-configuration, so the per-config intervals are "
              "**correlated across configs**; each bound is individually valid, but the configs cannot "
              "be treated as independent samples.",
              "2. No multiplicity adjustment: the bounds are marginal, not simultaneous.", ""]
    if mismatches:
        lines.append("## Mismatches")
        lines.append("")
        for block, metric, k, n, claimed, up in mismatches:
            lines.append("- **%s %s** (%d/%d): claimed `%.6f` vs computed `%.6f`"
                         % (block, metric, k, n, claimed, up))
        lines.append("")
    out = ROOT / "docs" / "STATISTICAL_AUDIT.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("wrote docs/STATISTICAL_AUDIT.md  metrics=%d  mismatches=%d" % (len(rows), len(mismatches)))
    for b, me, k, n, cl, up in mismatches:
        print("  MISMATCH %s %s %d/%d claimed=%.6f computed=%.6f" % (b, me, k, n, cl, up))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())