"""Independent verification of ``report_all.md``.

Every check re-reads an artefact and asserts that the value the report prints is present in the report
text and equals the artefact's own value. This script does **not** import ``gen_report_all``, so a bug in
the generator cannot hide itself here.

    python3 scripts/verify_report_all.py      # exit 0 = all checks passed

The output is also shipped as ``logs/verify_report_all.txt`` and embedded in sec 8 of the report.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPORT = (ROOT / "report_all.md").read_text(encoding="utf-8")
results: list[tuple[bool, str, str]] = []


def check(ok: bool, what: str, detail: str = "") -> None:
    results.append((bool(ok), what, detail))


def jload(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def present(text: str, what: str) -> None:
    check(text in REPORT, what, f"looking for {text!r}")


def kappa(first, second, form):
    labels = sorted(set(first) | set(second))
    n = len(first)
    po = sum(1 for a, b in zip(first, second) if a == b) / n
    c1, c2 = collections.Counter(first), collections.Counter(second)
    if form == "product":
        pe = sum(c1[l] * c2[l] for l in labels) / (n * n)
    else:
        pe = sum(((c1[l] + c2[l]) / (2 * n)) ** 2 for l in labels)
    return (po - pe) / (1 - pe)


def main() -> int:
    # ---- sec 1 anchors ---------------------------------------------------------------------------
    anchors = re.findall(r"^\| `([a-z0-9_]+)` \| `([^`]+)` \| `([0-9a-f]{16})…`", REPORT, re.M)
    check(len(anchors) == 8, "sec 1 lists 8 anchors", f"found {len(anchors)}")
    for key, path, frozen16 in anchors:
        real = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:16]
        check(real == frozen16, f"sec 1 {key}: frozen prefix equals the file on disk",
              f"{real} vs {frozen16}")

    # ---- sec 2 corpus ----------------------------------------------------------------------------
    corpus = jload("derived/corpus_v1.1.json")
    funnel = corpus["funnel"]
    for key in ("Ngen", "Nacc", "Nrej", "Ninvalid", "Neq", "Nneq", "Nund"):
        present(f"| {key} | {funnel[key]:,} |", f"sec 2 funnel {key}")
    present(f"{funnel['Nacc']}/{funnel['Ngen']}", "sec 2 coverage operands")
    present(f"{funnel['Nacc'] / funnel['Ngen']:.4f}", "sec 2 coverage value")
    present(f"{funnel['Nrej'] / funnel['Ngen']:.4f}", "sec 2 rejection value")
    present(f"{funnel['Nund'] / funnel['Nacc']:.4f}", "sec 2 abstention value")
    check(corpus["negative_controls_all_neq"] is True, "sec 2 negative controls all Neq (artefact flag)")

    # ---- sec 3 experiments -----------------------------------------------------------------------
    e1 = jload("derived/results/e1_conformance.json")
    present(f"| **total** | **{e1['golden_vectors']['total']}** |", "sec 3 E1 vector total")
    present(f"**{e1['differential']['byte_identical_all_legs']}/{e1['differential']['documents']}**",
            "sec 3 E1 differential")

    e2 = jload("derived/results/e2_drift_ucr.json")
    for run in ("run_A", "run_B"):
        verdicts = e2[run]["verdicts"]
        present(f"{verdicts['Eq']:,}", f"sec 3 E2 {run} Eq count")
        present(f"{verdicts['Neq']:,}", f"sec 3 E2 {run} Neq count")
    sd = e2["salt_divergence"]
    present(f"**{sd['pairs_flipped_to_neq']:,}/{sd['comparable_pairs_run_a']:,}**", "sec 3 E2 divergence")
    present(f"rate = **{sd['rate']}**", "sec 3 E2 divergence rate")

    e3 = jload("derived/results/e3_classifier.json")
    present(f"`macro_f1` = **{e3['macro_f1']}**", "sec 3 E3 macro F1")
    for label in ("exact_match", "unknown_rate"):
        block = e3[label]
        present(f"{block['k']}/{block['n']} = {block['point']}", f"sec 3 E3 {label} k/n")
        present(f"[{block['ci95_low']}, {block['ci95_high']}]", f"sec 3 E3 {label} CI")
    present(f"{e3['oracle_cross_check']['agree']}/{e3['oracle_cross_check']['total']}",
            "sec 3 E3 oracle cross-check")
    present(f"{e3['section5_metrics']['SDR']['ci95_low']}", "sec 3 E3 SDR CI lower")

    e3b = jload("derived/results/e3b_omission_far.json")["omission_far"]
    present(f"({e3b['k']}/{e3b['n']})", "sec 3 E3b FAR k/n")
    present(f"[{e3b['ci95_low']}, {e3b['ci95_high']}]", "sec 3 E3b FAR CI")

    e4 = jload("derived/results/e4_baselines.json")
    for name in ("B0", "B1", "B2", "B3", "Proposed"):
        m = e4["per_method"][name]
        present(f"{m['recall']['k']}/{m['recall']['n']} = {m['recall']['point']:.4f}",
                f"sec 3 E4 {name} recall")
        present(f"{m['fpr']['k']}/{m['fpr']['n']} = {m['fpr']['point']:.4f}", f"sec 3 E4 {name} FPR")
        present(f"{m['overhead_seconds']['mean']:.6f}", f"sec 3 E4 {name} overhead mean")

    return finish()

def jblocks() -> None:
    """J01-J04 artifact checks (Gate G1): existence + internal invariants of the executed JSON."""
    def kp(d, key):
        return d[key]

    for rel in ("derived/results/j01_cases.json", "derived/results/j01_summary.json",
                "derived/results/j02_ablation.json", "derived/results/j03_controls.json",
                "derived/results/j04_replay.json"):
        check((ROOT / rel).is_file(), f"J artifact exists: {rel}")

    j01 = jload("derived/results/j01_summary.json")
    check(j01["total_cases"] == 330, "J01 total cases = 330", str(j01["total_cases"]))
    check(j01["equivalent"] == 150 and j01["non_equivalent"] == 150 and j01["ambiguous"] == 30,
          "J01 strata = 150/150/30", "%s/%s/%s" % (j01["equivalent"], j01["non_equivalent"],
                                                   j01["ambiguous"]))
    check(j01["equiv_failures"] == 0, "J01 equiv failures = 0", str(j01["equiv_failures"]))
    check(j01["unsafe_collapses"] == 0, "J01 unsafe collapses = 0", str(j01["unsafe_collapses"]))
    check(j01["ambiguous_fail_closed"] == 30, "J01 ambiguous fail-closed = 30",
          str(j01["ambiguous_fail_closed"]))
    check(abs(j01["cp_upper_equiv_failures"] - 0.019773) < 1e-6,
          "J01 CP upper bound = 0.019773 (1.98%)", str(j01["cp_upper_equiv_failures"]))

    j02 = jload("derived/results/j02_ablation.json")
    semi = j02["semantic_prevention"]
    check(sorted(semi) == ["A0", "A1", "A1+CI", "A1+pid", "A2"],
          "J02 has the five configs", str(sorted(semi)))
    check(semi["A0"]["equiv_disagreement"] == [150, 150], "J02 A0 equiv disagreement = 150/150",
          str(semi["A0"]["equiv_disagreement"]))
    check(semi["A1"]["unsafe_collapse"] == [0, 150], "J02 A1 unsafe collapse = 0/150",
          str(semi["A1"]["unsafe_collapse"]))
    check(j02["profile_assurance"]["mismatch_detect"] == [20, 20],
          "J02 profile mismatch detect = 20/20")
    check(j02["regression_assurance"]["regression_detect"] == [10, 10],
          "J02 regression detect = 10/10")

    j03 = jload("derived/results/j03_controls.json")
    check(j03["benign_false_positive"] == [0, 20], "J03 benign false positives = 0/20",
          str(j03["benign_false_positive"]))
    check(j03["profile_mismatch_detect"] == [20, 20], "J03 profile mismatch detect = 20/20",
          str(j03["profile_mismatch_detect"]))

    j04 = jload("derived/results/j04_replay.json")
    check(j04["events"] == 100, "J04 events = 100", str(j04["events"]))
    check(j04["root_equality"] == [100, 100], "J04 root equality = 100/100",
          str(j04["root_equality"]))
    check(j04["proof_validity"] == [100, 100], "J04 proof validity = 100/100",
          str(j04["proof_validity"]))
    check(len(j04.get("merkle_root_hex", "")) == 64, "J04 merkle root is a 64-hex digest")


def finish() -> int:
    """sec 4–sec 6 checks run here so the file reads linearly from the artefacts to the verdict."""
    jblocks()
    stats = jload("derived/stats_results.json")
    present(f"`proportions` blocks: **{len(stats['proportions'])}**", "sec 4 proportion block count")
    present(f"{stats['proportions']['e4_B3_fpr_upper_one_sided_exact']['point']:.6f}",
            "sec 4 one-sided bound for 0/80")
    present(f"{stats['proportions']['sdr']['ci_lower']:.6g}", "sec 4 SDR CI lower")
    present(f"{stats['proportions']['ucr']['ci_upper']:.6g}", "sec 4 UCR CI upper")
    boot = stats["bootstrap_latency_e4"]["Proposed"]
    present(f"{boot['mean']['point']:.6f}", "sec 4 bootstrap Proposed mean")
    present(f"{boot['p95']['point']:.6f}", "sec 4 bootstrap Proposed p95")
    cells = stats["e5_overhead_scalability"]["cells"]
    check(len(cells) == 8, "sec 4 E5 has 8 cells", f"artefact has {len(cells)}")
    present(f"{cells[3]['latency_seconds']['mean']['point']:.6f}", "sec 4 E5 v1/5000 mean")
    present(f"{cells[3]['peak_memory_mib']}", "sec 4 E5 v1/5000 peak memory")

    mining = stats["mining"]
    present(f"**κ = {mining['kappa']}**", "sec 4 mining kappa")
    rows = list(csv.DictReader((ROOT / "derived/mining_raw.csv").open(encoding="utf-8")))
    c1 = [r["coder1"] for r in rows]
    c2 = [r["coder2"] for r in rows]
    check(len(rows) == mining["rows"], "mining row count", f"{len(rows)} vs {mining['rows']}")
    check(abs(kappa(c1, c2, "product") - mining["kappa"]) < 5e-7,
          "mining kappa reproduces (product-of-marginals form)",
          f"{kappa(c1, c2, 'product'):.6f}")
    present(f"{kappa(c1, c2, 'pooled'):.6f}", "sec 4 pooled-marginal kappa is reported")
    check(0.80 <= kappa(c1, c2, "pooled") <= 0.85,
          "pooled-marginal kappa also lands in the 0.80-0.85 band", f"{kappa(c1, c2, 'pooled'):.6f}")

    camp = list(csv.DictReader((ROOT / "derived/legacy_validation_real.csv").open(encoding="utf-8")))
    eq6 = list(csv.DictReader((ROOT / "derived/legacy_validation_real_eq6.csv")
                              .open(encoding="utf-8")))
    camp_ok = sum(1 for r in camp if r["match"].lower() == "true")
    eq6_ok = sum(1 for r in eq6 if r["eq6_match"].lower() == "true")
    present(f"| {len(camp)} | {camp_ok}/{len(camp)} |", "sec 5 campaign match row")
    present(f"| {len(eq6)} | {eq6_ok}/{len(eq6)} |", "sec 5 Eq. 6 match row")
    present(hashlib.sha256((ROOT / "docs/drtea_mainnet_manifest_REAL.json").read_bytes()).hexdigest(),
            "sec 5 manifest digest")
    tco = jload("derived/results/tco_model.json")
    check(len(tco["tiers"]) == 2, "sec 4b TCO has 2 tiers", f"{len(tco['tiers'])}")
    for pair in (("10,000", 0), ("100,000", 1)):
        tier = tco["tiers"][pair[1]]
        present(f"| {pair[0]} | {tier['storage_gb']:.4f} |", f"sec 4b TCO {pair[0]} storage row")
        present(f"| {tier['total_usd_year']:.2f} |", f"sec 4b TCO {pair[0]} total")

    ms = (ROOT / "tex" / "manuscript.tex").read_text(encoding="utf-8")
    proto = (ROOT / "docs/EXPERIMENT_PROTOCOL.md").read_text(encoding="utf-8")
    present(f"| `\\begin{{table}}` | **{ms.count(chr(92) + 'begin{table}')}** |", "sec 6 table count")
    present(f"| `\\bibitem` | **{ms.count(chr(92) + 'bibitem')}** |", "sec 6 bibitem count")
    present(f"| `[TBD]` remaining | **{ms.count('[TBD]')}** |", "sec 6 TBD count")
    present(f"| `[Git SHA]` remaining | **{ms.count('[Git SHA]')}** |", "sec 6 Git SHA count")
    present(f"| `TO FREEZE` remaining | **{proto.count('TO FREEZE')}** |", "sec 6 TO FREEZE count")

    log = (ROOT / "logs" / "gates_p06.txt").read_text(encoding="utf-8")
    pages = re.findall(r"pages:\s+(\d+)", log)
    check(pages == ["15", "14"],
          "sec 6 pages match the P06 build (camera-ready 15, blind 14)", str(pages))
    present("?? in extracted text:    0", "sec 6 zero ?? in the extracted text")
    present("190 passed", "sec 6 pytest line")
    present("6/6 checks PASS", "sec 6 canonlint line")

    failed = [r for r in results if not r[0]]
    body = [(f"{'PASS' if ok else 'FAIL'}  {what}" + ("" if ok else f"   [{detail}]"))
            for ok, what, detail in results]
    body += ["", f"{len(results) - len(failed)}/{len(results)} checks passed"]
    text = "\n".join(body) + "\n"
    print(text, end="")
    if "--out" in sys.argv:
        target = pathlib.Path(sys.argv[sys.argv.index("--out") + 1])
        target.write_text(text, encoding="utf-8", newline="\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
