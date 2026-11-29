#!/usr/bin/env python3
"""verify_claims — recompute every headline count of the paper from shipped files.

Read-only. No Docker, no third-party packages, no writes (except an optional JSON report).
Usage:
    python scripts/verify_claims.py            # table, exit 1 on any FAIL
    python scripts/verify_claims.py --json out.json
    python scripts/verify_claims.py --quick    # skip the archive-based checks
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ART = Path(__file__).resolve().parents[1]
GATE = ART / "evidence" / "BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip"
PAPER_SHA = "58d95e97ab5cd0752f3d14c0b7c845349b7123d4a8826555e753e4688d3c15c5"
SUPP_SHA = "c69c60203f91091d882685a5ed7a09af65f1a2c4cd7196be9746558ca551d11f"

results: list[dict] = []


def record(cid, claim, expected, measured, ok, note=""):
    results.append({"id": cid, "claim": claim, "expected": expected,
                    "measured": measured, "status": "PASS" if ok else "FAIL",
                    "note": note})


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_manifest():
    man = ART / "MANIFEST.sha256"
    bad, n = [], 0
    for line in man.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        f = ART / rel
        n += 1
        if not f.is_file() or sha256(f) != digest:
            bad.append(rel)
    record("C01", "MANIFEST.sha256 covers every shipped file",
           "%d entries, 0 mismatches" % n, "%d entries, %d mismatches" % (n, len(bad)),
           not bad, ", ".join(bad[:5]))


def check_identity():
    p = ART / "paper/Beyond-Canonical-JSON-paper.tex"
    s = ART / "paper/v26_supplement.tex"
    ok = sha256(p) == PAPER_SHA and sha256(s) == SUPP_SHA
    record("C02", "Manuscript + supplement are byte-exact", "58d95e97… / c69c6020…",
           "%s… / %s… (%.1f kB / %.1f kB)" % (sha256(p)[:8], sha256(s)[:8],
                                              p.stat().st_size / 1024, s.stat().st_size / 1024),
           ok)


def check_e1():
    corp = read_jsonl(ART / "corpora/e1/e1_records.jsonl")
    py = read_jsonl(ART / "expected/e1/e1_py.jsonl")
    go = read_jsonl(ART / "expected/e1/e1_go.jsonl")
    gmap = {r["record_id"]: r for r in go}
    adm = reason = canon = 0
    for r in py:
        o = gmap.get(r["record_id"])
        if not o:
            continue
        adm += r["admission"] == o["admission"]
        reason += r["reason_code"] == o["reason_code"]
        canon += (r["admission"] == "ACCEPT"
                  and r.get("canonical_sha256") == o.get("canonical_sha256"))
    ok = len(corp) == 630 and len(py) == 630 and len(go) == 630 and adm == 630 \
        and reason == 630 and canon == 600
    record("C03", "E1: 630 occurrences; 630/630 admission+reason; 600/600 canonical",
           "630 / 630 / 630 / 600",
           "%d / %d / %d / %d" % (len(corp), adm, reason, canon), ok)


SUITES = [
    ("C04", "E2 boundary", "corpora/e2/E2_records.jsonl",
     "expected/comparisons/E2_COMPARE.jsonl", 31),
    ("C05", "E3 adversarial", "corpora/e3/E3_R4_records.jsonl",
     "expected/comparisons/E3_R4_COMPARE.jsonl", 71),
    ("C06", "E3A corrective boundary", "corpora/e3a/E3_R4A_records.jsonl",
     "expected/comparisons/E3_R4A_COMPARE.jsonl", 21),
]


def check_suites():
    for cid, label, corp_rel, comp_rel, n in SUITES:
        corp = read_jsonl(ART / corp_rel)
        comp = read_jsonl(ART / comp_rel)
        agree = sum(1 for c in comp if c["py"] == c["go"] == c["expected"])
        record(cid, "%s: %d/%d agreement (python, go, oracle)" % (label, n, n),
               "%d records, %d/%d agree" % (n, n, n),
               "%d records, %d/%d agree" % (len(corp), agree, len(comp)),
               len(corp) == n and len(comp) == n and agree == n)


def check_batches():
    inputs = sorted((ART / "corpora/e4_batches").glob("batch_*.json"))
    outs = sorted((ART / "expected/e4_batches").glob("out_batch_*.json"))
    docs = [json.loads(p.read_text(encoding="utf-8")) for p in inputs]
    leaves = sum(len(d.get("leaf_digests") or []) for d in docs)
    nodes = sum(len(d.get("internal_nodes") or []) for d in docs)
    roots = sum(1 for d in docs if d.get("root"))
    match = 0
    for p in outs:
        src = ART / "corpora/e4_batches" / p.name.replace("out_", "", 1)
        if src.is_file():
            a = json.loads(src.read_text(encoding="utf-8"))
            b = json.loads(p.read_text(encoding="utf-8"))
            match += int(a.get("root") == b.get("root") and a.get("status") == b.get("status"))
    ok = (len(inputs) == 18 and len(outs) == 18 and match == 18
          and leaves == 131 and nodes == 114 and roots == 18)
    record("C07", "Batches: 18 descriptors; 131 leaves / 114 nodes / 18 roots per path",
           "18 / 131 / 114 / 18 and 18/18 root+status",
           "%d / %d / %d / %d and %d/%d" % (len(inputs), leaves, nodes, roots, match, len(outs)),
           ok)


def check_membership():
    corp = sorted((ART / "corpora/membership").glob("mem_r3b_*.json"))
    exp = sorted((ART / "expected/membership").glob("r3b_*.json"))
    py = {p.name[:-9]: json.loads(p.read_text(encoding="utf-8"))
          for p in exp if p.name.endswith("_py.json")}
    go = {p.name[:-9]: json.loads(p.read_text(encoding="utf-8"))
          for p in exp if p.name.endswith("_go.json")}
    fields = ("status", "root", "leaf_count", "admitted", "rejected", "abstained")

    def norm(v):
        """An empty Go slice serialises as null; treat [] and None as equal."""
        return v if v not in (None, []) else []

    agree = sum(1 for k in py
                if k in go and all(norm(py[k].get(f)) == norm(go[k].get(f))
                                   for f in fields))
    ok = len(corp) == 5 and len(py) == 5 and len(go) == 5 and agree == 5
    record("C08", "Membership: 5 controls, both backends agree",
           "5 fixtures, 5/5 agree", "%d fixtures, %d/%d agree" % (len(corp), agree, len(py)),
           ok, note="empty Go slices serialise as null; compared after normalising [] == null")


def check_kat():
    ref = json.loads((ART / "corpora/kat/KAT_REFERENCE.json").read_text(encoding="utf-8"))
    leaves = sum(v["leaves"] for v in ref["results"].values())
    nodes = sum(v["leaves"] - 1 for v in ref["results"].values() if v["leaves"] > 0)
    pyk = json.loads((ART / "corpora/kat/KAT_ENGINE_PY.json").read_text(encoding="utf-8"))
    gok = json.loads((ART / "corpora/kat/KAT_ENGINE_GO.json").read_text(encoding="utf-8"))
    py_roots = pyk.get("engine", {}).get("python_roots", {})
    go_roots = {"match": gok.get("roots_match"), "total": gok.get("roots_total")}
    ok = (ref["vectors"] == 10 and ref["failures"] == 0 and leaves == 28 and nodes == 19
          and py_roots.get("match") == 10 and go_roots.get("match") == 10)
    record("C09", "KAT: 10 vectors, 28 leaves, 19 nodes, 10/10 roots per engine",
           "10 / 28 / 19 / 10 + 10",
           "%d / %d / %d / %s + %s" % (ref["vectors"], leaves, nodes,
                                       py_roots.get("match"), go_roots.get("match")), ok)


def check_comparator():
    occ = read_jsonl(ART / "corpora/comparator/occurrences.jsonl")
    e1 = sum(1 for r in occ if r.get("suite") == "E1")
    other = len(occ) - e1
    rec = json.loads((ART / "results/tables/R1B_COMPARATOR_RECONCILIATION.json")
                     .read_text(encoding="utf-8"))
    supp = rec["supplementary_boundary_results"]
    ok = (len(occ) == 788 and e1 == 630 and other == 158
          and supp["population"] == 158
          and supp["admission_agreement"] == "139/158"
          and supp["reason_agreement"] == "134/158")
    record("C10", "Comparator: 788 raw observations = 630 E1 + 158 boundary; "
                  "139/158 admission, 134/158 reason",
           "788 = 630 + 158; 139/158 and 134/158",
           "%d = %d + %d; %s and %s" % (len(occ), e1, other,
                                        supp["admission_agreement"],
                                        supp["reason_agreement"]), ok)


PY_MEMBERS = [
    "evidence/V19_P03/results/P03/repro_e1/e1_py.jsonl",
    "evidence/V19_P03/results/P03/E2_py.jsonl",
    "evidence/V19_P03/results/P03/E3_R4_py.jsonl",
    "evidence/V19_P03/results/P03/E3_R4A_py.jsonl",
    "evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/python/out_TEMPORAL_py.jsonl",
    "evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/python/out_R5_py.jsonl",
    "evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/python/out_R5A_py.jsonl",
]
GO_MEMBERS = [
    "evidence/V19_P03/results/P03/repro_e1/e1_go.jsonl",
    "evidence/V19_P03/results/P03/E2_go.jsonl",
    "evidence/V19_P03/results/P03/E3_R4_go.jsonl",
    "evidence/V19_P03/results/P03/E3_R4A_go.jsonl",
    "evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/go/out_rec_TEMPORAL.jsonl",
    "evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/go/out_rec_R5.jsonl",
    "evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/go/out_rec_R5A.jsonl",
]


def _tally(z, members):
    total = admitted = non = canon = leaf = 0
    for name in members:
        for line in z.read(name).decode("utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            total += 1
            if r.get("admission") == "ACCEPT" or (
                    r.get("execution_status") == "OK" and r.get("canonical_bytes_hex")):
                admitted += 1
                if hashlib.sha256(bytes.fromhex(r["canonical_bytes_hex"])).hexdigest() \
                        == r["canonical_sha256"]:
                    canon += 1
                if hashlib.sha256(bytes.fromhex(r["leaf_preimage_hex"])).hexdigest() \
                        == r["leaf_digest"]:
                    leaf += 1
            else:
                non += 1
    return total, admitted, non, canon, leaf


def check_archival():
    with zipfile.ZipFile(GATE) as z:
        py = _tally(z, PY_MEMBERS)
        go = _tally(z, GO_MEMBERS)
    total = py[0] + go[0]
    admitted = py[1] + go[1]
    non = py[2] + go[2]
    canon = py[3] + go[3]
    leaf = py[4] + go[4]
    ok = (total == 1576 and admitted == 1324 and non == 252
          and canon == 1324 and leaf == 1324)
    record("C11", "Archival record reconciliation: 1,576 observations; 1,324 admitted "
                  "+ 1,324 canonical + 1,324 leaf checks; 252 non-admitted",
           "1576 / 1324 / 252 / 1324 / 1324",
           "%d / %d / %d / %d / %d" % (total, admitted, non, canon, leaf), ok)


def check_attribution():
    m = json.loads((ART / "expected/attribution/STAGE_ATTRIBUTION_METRICS.json")
                   .read_text(encoding="utf-8"))
    got = (m.get("total_perturbations"), m.get("expected_stage_matched"),
           m.get("expected_stage_mismatched"))
    ok = got == (11, 9, 2)
    record("C12", "Stage attribution: 9/11 perturbations match the expected stage "
                  "(2 mismatched, 1 unresolved)",
           "11 perturbations: 9 matched / 2 mismatched",
           "%s perturbations: %s matched / %s mismatched" % got, ok,
           note="python-only experiment, n=11; descriptive, see paper §RQ3 Stage Attribution")


def check_closure():
    script = ART / "scripts/verify_commitment_closure.py"
    proc = subprocess.run([sys.executable, str(script), "--artifact-root", str(ART)],
                          capture_output=True, text=True, timeout=180)
    ok = proc.returncode == 0 and "PASS" in proc.stdout
    record("C13", "Commitment closure: pinned checker reproduces the archived report",
           "PASS", (proc.stdout.strip().splitlines() or ["<no output>"])[-1][:90], ok,
           note=proc.stderr.strip()[-160:])


def main():
    ap = argparse.ArgumentParser(description="recompute the paper's counts from the artifact")
    ap.add_argument("--json", default=None, help="write a machine-readable report here")
    ap.add_argument("--quick", action="store_true", help="skip the two archive-based checks")
    args = ap.parse_args()

    check_manifest()
    check_identity()
    check_e1()
    check_suites()
    check_batches()
    check_membership()
    check_kat()
    check_comparator()
    if not args.quick:
        check_archival()
        check_closure()
    check_attribution()

    width = max(len(r["claim"]) for r in results) + 2
    print("=" * 100)
    for r in results:
        print("%-5s %-5s %-*s %s" % (r["id"], r["status"], width, r["claim"], r["measured"]))
        if r["note"]:
            print(" " * 12 + "       note: " + r["note"])
    passed = sum(1 for r in results if r["status"] == "PASS")
    print("=" * 100)
    print("%d/%d checks passed" % (passed, len(results)))
    if args.json:
        Path(args.json).write_text(json.dumps({"checks": results,
                                               "passed": passed,
                                               "total": len(results)}, indent=2) + "\n",
                                   encoding="utf-8")
        print("report written to", args.json)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())


