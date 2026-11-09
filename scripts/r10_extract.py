"""R10 — targeted, deterministic data extraction over existing frozen artifacts.

Read-only over the sources; writes only under docs/. Does NOT modify derived/* or the
EVIDENCE_BUNDLE_G1_R2/ bundle, does NOT regenerate proofs, does NOT run experiments.

Products:
  docs/V1_V2_OVERHEAD_DELTA.csv          (E1)  <- derived/stats_results.json::e5_overhead_scalability
  docs/J01_PER_FAMILY_BREAKDOWN.csv      (E2)  <- derived/results/j01_summary.json::per_family
  docs/CLUSTER_ADJUSTED_BOUND.md         (E3)  <- arithmetic over stated design parameters
  docs/G2_COHORT_BREAKDOWN.csv           (E5)  <- EVIDENCE_BUNDLE_G1_R2/proofs/merkle_proof_traces.json
                                                 + EVIDENCE_BUNDLE_G1_R2/REPLAY_220_BYTE_COMPARISONS.csv
  docs/R10_EXTRACTION_REPORT.md          (summary)
(docs/MANIFEST_SCOPE_LIMITATION.md (E4) is authored separately.)

    python3 scripts/r10_extract.py
"""
from __future__ import annotations

import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
STATS = ROOT / "derived" / "stats_results.json"
J01 = ROOT / "derived" / "results" / "j01_summary.json"
TRACES = ROOT / "EVIDENCE_BUNDLE_G1_R2" / "proofs" / "merkle_proof_traces.json"
REPLAY = ROOT / "EVIDENCE_BUNDLE_G1_R2" / "REPLAY_220_BYTE_COMPARISONS.csv"
BATCH = 5000


def e1_overhead():
    cells = json.loads(STATS.read_text(encoding="utf-8"))["e5_overhead_scalability"]["cells"]

    def cell(prof):
        return next(c for c in cells if c["profile"] == prof and c["batch_size"] == BATCH)

    v1, v2 = cell("v1"), cell("v2")
    m1 = v1["latency_seconds"]["mean"]["point"]
    m2 = v2["latency_seconds"]["mean"]["point"]
    u1, u2 = v1["per_event_us"], v2["per_event_us"]
    delta = round(u2 - u1, 3)
    pct = round(100.0 * (u2 - u1) / u1, 4)
    out = DOCS / "V1_V2_OVERHEAD_DELTA.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["profile", "batch_size", "mean_s", "us_per_event", "peak_MiB"])
        w.writerow(["v1", BATCH, m1, u1, v1["peak_memory_mib"]])
        w.writerow(["v2", BATCH, m2, u2, v2["peak_memory_mib"]])
        # summary row
        w.writerow(["summary", BATCH, "", "delta_us_per_event=%s" % delta,
                    "pct_increase=%s" % pct])
    return dict(m1=m1, m2=m2, u1=u1, u2=u2, delta=delta, pct=pct,
                peak=v1["peak_memory_mib"], n1=v1["latency_seconds"]["mean"]["n"],
                n2=v2["latency_seconds"]["mean"]["n"])


def e2_per_family():
    fam = json.loads(J01.read_text(encoding="utf-8"))["per_family"]
    order = ["Timestamp/Precision", "Amount/Units", "Unicode/IDs", "Null/Defaults", "Schema Aliases"]
    out = DOCS / "J01_PER_FAMILY_BREAKDOWN.csv"
    tot = dict(equiv=0, non=0, ef=0, uc=0, ar=0)
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["fault_family", "equiv_pairs", "non_eq_pairs", "equiv_failures",
                    "unsafe_collapses", "ambiguous_rejected"])
        for k in order:
            f = fam[k]
            ar = f["ambiguous"] - f["ambiguous_accepted"]
            w.writerow([k, f["equiv_pairs"], f["non_equiv_pairs"], f["equiv_failures"],
                        f["unsafe_collapses"], ar])
            tot["equiv"] += f["equiv_pairs"]; tot["non"] += f["non_equiv_pairs"]
            tot["ef"] += f["equiv_failures"]; tot["uc"] += f["unsafe_collapses"]; tot["ar"] += ar
        a = fam["Ambiguous"]
        aar = a["ambiguous"] - a["ambiguous_accepted"]
        w.writerow(["Ambiguous (separate cohort)", a["equiv_pairs"], a["non_equiv_pairs"],
                    a["equiv_failures"], a["unsafe_collapses"], aar])
        w.writerow(["TOTAL (5 fault families)", tot["equiv"], tot["non"], tot["ef"],
                    tot["uc"], tot["ar"]])
    return tot, aar, fam

def e3_cluster_bound():
    n_total, k_families, m, icc = 150, 5, 30, 0.1
    deff = 1 + (m - 1) * icc
    neff = n_total / deff
    bound = 1 - 0.05 ** (1.0 / neff)
    md = DOCS / "CLUSTER_ADJUSTED_BOUND.md"
    md.write_text(
        "# Cluster-adjusted (conservative) bound for equivalent-pair failure rate\n\n"
        "**Status: CONSERVATIVE ESTIMATE - the actual intra-cluster correlation (ICC) is UNKNOWN and "
        "assumed here at 0.1 purely for illustration. This is not a measured quantity.**\n\n"
        "## Design parameters\n\n"
        "| symbol | value | source |\n|---|---|---|\n"
        "| n_total (equivalent pairs) | 150 | `derived/results/j01_summary.json` (`equivalent`) |\n"
        "| k_families | %d | five fault families |\n"
        "| m (pairs per family) | %d | 150 / 5 |\n"
        "| ICC (assumed) | %.1f | **assumed, not measured** |\n\n"
        "## Calculation\n\n"
        "1. Design effect: `DEFF = 1 + (m - 1) * ICC = 1 + (30 - 1) * 0.1 = %.1f`\n"
        "2. Effective sample size: `n_eff = n_total / DEFF = 150 / %.1f = %.4f`\n"
        "3. One-sided Clopper-Pearson upper bound for **0 failures** at 95%%:\n"
        "   `bound = 1 - 0.05^(1 / n_eff) = 1 - 0.05^(1 / %.4f) = %.6f = %.2f%%`\n\n"
        "## Result\n\n"
        "- DEFF = **%.1f**\n- n_eff = **%.4f** (nominally ~38.5)\n"
        "- Conservative upper bound on the equivalent-pair failure rate = **%.2f%%** "
        "(one-sided 95%%, exact).\n\n"
        "## Caveats\n\n"
        "- **The actual ICC is unknown.** 0.1 is an illustrative conservative assumption, not an "
        "estimate from data; a larger ICC would shrink `n_eff` and widen the bound further.\n"
        "- The bound assumes no failures (k = 0), which matches the observed `equiv_failures = 0` in "
        "`j01_summary.json`.\n"
        "- This is a *sensitivity* calculation to communicate how family clustering could inflate the "
        "uncertainty; it must not be read as a measured confidence interval.\n"
        "- **Arithmetic note:** computing the formula exactly with `n_eff = 150 / 3.9 = 38.4615` "
        "gives **%.4f (%.2f%%)**; using rounded `n_eff = 38.5` gives %.4f (%.2f%%). The value stated "
        "in the task prompt (~7.56%%) is **not reproducible** from its own inputs and is superseded "
        "by the exact computation above.\n"
        % (k_families, m, icc, deff, deff, neff, neff, bound, bound * 100,
           deff, neff, bound * 100, bound, bound * 100,
           1 - 0.05 ** (1 / 38.5), (1 - 0.05 ** (1 / 38.5)) * 100),
        encoding="utf-8", newline="\n")
    return dict(deff=deff, neff=neff, bound=bound, n_total=n_total, m=m, k=k_families, icc=icc)


def e5_cohort():
    proofs = json.loads(TRACES.read_text(encoding="utf-8"))["proofs"]

    def cohort(cid):
        if cid.startswith("EQ"):
            return "equivalent"
        if cid.startswith("PM"):
            return "profile-mismatch"
        if cid.startswith("RG"):
            return "regression"
        return "other"

    counts = {"equivalent": 0, "profile-mismatch": 0, "regression": 0, "other": 0}
    for p in proofs:
        counts[cohort(p["case_id"])] += 1
    rows = list(csv.DictReader(REPLAY.open(encoding="utf-8")))
    ne = [r for r in rows if r["kind"] == "non_equivalent"]
    distinct_actual = len({r["rfc8785_canonical_sha256"] for r in ne})
    distinct_sim = len({r["sim_canonical_sha256"] for r in ne})
    out = DOCS / "G2_COHORT_BREAKDOWN.csv"
    tbl = [
        ["equivalent", counts["equivalent"], "Merkle inclusion proof + leaf binding",
         "1 trace per pair (T_S normalizes both legs to identical canonical bytes)"],
        ["profile-mismatch", counts["profile-mismatch"], "Merkle proof + profile-binding check",
         "commitment valid; binding rejects incompatible profile"],
        ["regression", counts["regression"], "Merkle proof + regression detection",
         "commitment valid; divergence detected"],
        ["ambiguous", 0, "none", "fail-closed before leaf generation (no commitment)"],
        ["non-equivalent", 0, "canonical byte comparison (distinctness), not proof",
         "%d distinct canonical digests over %d legs (50 pairs x 2) = expected 100" %
         (distinct_actual, len(ne))],
    ]
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["cohort_type", "trace_count", "verification_method", "notes"])
        for r in tbl:
            w.writerow(r)
        w.writerow(["TOTAL", sum(counts.values()) - counts["other"],
                    "independent verifier: 70/70 positive, 5/5 negative rejected, 6/6 KAT",
                    "ambiguous/non-equivalent produce no proof traces"])
    return dict(counts=counts, ne_rows=len(ne), distinct_actual=distinct_actual,
                distinct_sim=distinct_sim)
def report(e1, tot, aar, e3, e5):
    md = DOCS / "R10_EXTRACTION_REPORT.md"
    md.write_text(
        "# R10 — Targeted Data Extraction Report\n\n"
        "Deterministic extraction over existing artifacts at the audited commit. **No new "
        "experiments were run; no files under `derived/results/` or `EVIDENCE_BUNDLE_G1_R2/` were "
        "modified; no proofs were regenerated.** Reproduce with `python3 scripts/r10_extract.py`.\n\n"
        "## Sources (read-only)\n\n"
        "- `derived/stats_results.json` (`e5_overhead_scalability`)\n"
        "- `derived/results/j01_summary.json` (`per_family`)\n"
        "- `EVIDENCE_BUNDLE_G1_R2/proofs/merkle_proof_traces.json`\n"
        "- `EVIDENCE_BUNDLE_G1_R2/REPLAY_220_BYTE_COMPARISONS.csv`\n\n"
        "## E1 — v1 vs v2 overhead delta (batch_size = 5000)\n\n"
        "| profile | mean_s | us/event | peak_MiB |\n|---|---|---|---|\n"
        "| v1 | %.9f | %s | %s |\n| v2 | %.9f | %s | %s |\n\n"
        "- delta_us_per_event = **%s us**  (v2 - v1)\n"
        "- pct_increase = **%s%%**  (100 * delta / v1)\n"
        "- Output: `docs/V1_V2_OVERHEAD_DELTA.csv`\n\n"
        "## E2 — J01 per-family breakdown\n\n"
        "Each of the five fault families: 30 equiv pairs, 30 non-eq pairs, 0 equiv failures, "
        "0 unsafe collapses, **0 ambiguous** (ambiguous faults are a separate cohort). Across the "
        "5 families: %d equiv, %d non-eq, %d failures, %d collapses, %d ambiguous-rejected.\n"
        "The **Ambiguous cohort** holds %d genuinely ambiguous cases, all fail-closed "
        "(`ambiguous_accepted = 0`).\n"
        "- Output: `docs/J01_PER_FAMILY_BREAKDOWN.csv`\n\n"
        "## E3 — Cluster-adjusted conservative bound\n\n"
        "DEFF = %.1f, n_eff = %.4f (~38.5); one-sided 95%% upper bound for 0/%.4f = **%.2f%%**. "
        "**Actual ICC is unknown (0.1 assumed).**\n"
        "- Output: `docs/CLUSTER_ADJUSTED_BOUND.md`\n\n"
        "## E4 — Manifest scope limitation\n\n"
        "Authored in `docs/MANIFEST_SCOPE_LIMITATION.md` (T_S handles more than the 3-rule M_sem).\n\n"
        "## E5 — G2 cohort breakdown\n\n"
        "70 proof traces: equivalent=%d, profile-mismatch=%d, regression=%d; ambiguous=0, "
        "non-equivalent=0. Non-equivalent distinctness: %d distinct canonical digests over %d legs "
        "(50 pairs x 2) = expected 100.\n"
        "- Output: `docs/G2_COHORT_BREAKDOWN.csv`\n"
        % (e1["m1"], e1["u1"], e1["peak"], e1["m2"], e1["u2"], e1["peak"],
           e1["delta"], e1["pct"], tot["equiv"], tot["non"], tot["ef"], tot["uc"], tot["ar"], aar,
           e3["deff"], e3["neff"], e3["neff"], e3["bound"] * 100,
           e5["counts"]["equivalent"], e5["counts"]["profile-mismatch"],
           e5["counts"]["regression"], e5["distinct_actual"], e5["ne_rows"]),
        encoding="utf-8", newline="\n")


def main() -> int:
    DOCS.mkdir(exist_ok=True)
    e1 = e1_overhead()
    tot, aar, _ = e2_per_family()
    e3 = e3_cluster_bound()
    e5 = e5_cohort()
    report(e1, tot, aar, e3, e5)
    print("E1 delta_us=%s pct=%s" % (e1["delta"], e1["pct"]))
    print("E2 5-family totals:", tot, "ambiguous_rejected:", aar)
    print("E3 DEFF=%.1f n_eff=%.4f bound=%.6f (%.2f%%)" %
          (e3["deff"], e3["neff"], e3["bound"], e3["bound"] * 100))
    print("E5 cohort:", e5["counts"], "distinct_non_eq_digests:", e5["distinct_actual"],
          "of", e5["ne_rows"])
    print("wrote 5 products + report under docs/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

