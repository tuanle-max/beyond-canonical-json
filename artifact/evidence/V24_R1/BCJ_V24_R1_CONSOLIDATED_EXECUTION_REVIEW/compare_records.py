import hashlib, json, pathlib, subprocess, sys, zipfile

EXP = pathlib.Path(r"<EXTERNAL_WORKSPACE_BCJ-P04-R3>\experiments")
V24, R = EXP / "v24", EXP / "v24/phase2"
IN = V24 / "inputs"
GI, GO = R / "go_in", R / "go_out"
P03 = [p for p in EXP.rglob("BCJ_V19_P03_FINAL_QA_CLOSED_REVIEW.zip")][0]
EV = EXP / "v20_r2/package_v21/release_candidate/evidence"
PY = sys.executable
FIELDS = ("admission", "decision", "reason_code", "canonical_bytes_hex", "canonical_hex", "canonical_sha256", "leaf_digest")


def jl(b):
    return [json.loads(l) for l in b.decode("utf-8").splitlines() if l.strip()]


def cmp(got, exp):
    g = {r["record_id"]: r for r in got}
    n = bad = 0; s = []
    for e in exp:
        rid = e.get("record_id")
        if rid not in g:
            bad += 1; s.append([rid, "MISSING"]); continue
        n += 1
        for f in FIELDS:
            if f in e and f in g[rid] and e[f] != g[rid][f]:
                bad += 1; s.append([rid, f]); break
    return {"expected": len(exp), "compared": n, "mismatches": bad, "samples": s[:3],
            "status": "PASS" if bad == 0 and n == len(exp) else "FAIL"}


def main():
    z = zipfile.ZipFile(P03)
    res = {"records": {}, "batches": {}, "membership": {}, "kat_reference": {}}
    src = {"E1": "results/P03/repro_e1/e1_go.jsonl", "E2": "results/P03/E2_go.jsonl",
           "E3": "results/P03/E3_R4_go.jsonl", "E3A": "results/P03/E3_R4A_go.jsonl"}
    for tag, n in src.items():
        got = jl((GO / ("rec_%s.jsonl" % tag)).read_bytes())
        res["records"][tag] = cmp(got, jl(z.read(n)))
    for tag, f in (("TEMPORAL", "r4_GO_TEMPORAL_R4.jsonl"), ("R5", "r5_GO_ALIAS_RAW.jsonl"),
                   ("R5A", "r5a_GO_ALIAS_SUPPLEMENT_RAW.jsonl")):
        res["records"][tag] = cmp(jl((GO / ("rec_%s.jsonl" % tag)).read_bytes()), jl((EV / f).read_bytes()))
    e4exp = {r["batch_id"]: r for r in jl(z.read("results/P03/P03_E4_GO_RESULTS.jsonl"))}
    roots = {r["batch_id"]: r for r in jl(z.read("results/P03/P03_E4_EXPECTED_ROOTS.jsonl"))} \
        if "results/P03/P03_E4_EXPECTED_ROOTS.jsonl" in z.namelist() else {}
    ok = 0
    for p in sorted(GO.glob("batch_*.json")):
        g = json.loads(p.read_text(encoding="utf-8")); bid = p.stem.replace("batch_", "")
        e = e4exp.get(bid, {})
        good = (g.get("status") == e.get("status")) and (g.get("root") == e.get("root")) \
            and (bid not in roots or g.get("root") == roots[bid].get("root"))
        res["batches"][bid] = {"go_status": g.get("status"), "root_match": good, "leaves": len(g.get("leaves", []) or []),
                               "nodes": len(g.get("internal_nodes", []) or [])}
        ok += 1 if good else 0
    res["batches"]["_summary"] = {"total": len(list(GO.glob('batch_*.json'))), "root_match": ok}
    memexp = {n.split("/")[-1]: n for n in z.namelist() if n.startswith("results/P03/r3b_") and n.endswith("_go.json")}
    mok = 0
    for p in sorted(GO.glob("r3b_*.json")):
        g = json.loads(p.read_text(encoding="utf-8"))
        cand = [n for n in z.namelist() if p.stem in n and n.endswith(".json") and "_go" in n]
        e = json.loads(z.read(cand[0])) if cand else {}
        diffs = {k: [e.get(k), g.get(k)] for k in ("status", "root", "missing_required", "leaf_count", "admitted", "rejected", "abstained")
                 if k in e and e.get(k) != g.get(k)}
        good = not diffs and bool(e)
        res["membership"][p.stem] = {"go_status": g.get("status"), "match": good, "diffs": diffs}
        mok += 1 if good else 0
    res["membership"]["_summary"] = {"total": len(list(GO.glob('r3b_*.json'))), "match": mok}
    v = jl(z.read("results/P02/COMMITMENT_V3_KAT.P03FINAL.jsonl"))


    def node(a, b):
        return hashlib.sha256(b"\x01" + a + b).digest()


    def root_of(leaves):
        if not leaves:
            return hashlib.sha256(b"\x02\x00").digest()
        if len(leaves) == 1:
            return leaves[0]
        k = 1
        while k * 2 < len(leaves):
            k *= 2
        return node(root_of(leaves[:k]), root_of(leaves[k:]))

    kat_ok = 0
    for vec in v:
        leaves = [bytes.fromhex(x) for x in (vec.get("leaf_digests") or [])]
        pid = vec.get("pid_sem") or vec.get("profile_id")
        cd = vec.get("construction_digest") or vec.get("construction_id")
        can = vec.get("canonical_bytes_hex") or []
        pre = None
        if pid and cd and can:
            pre = [hashlib.sha256(b"\x00\x03" + bytes.fromhex(pid) + bytes.fromhex(cd) + bytes.fromhex(c)).digest()
                   for c in can]
        r = root_of(leaves).hex() if leaves else None
        exp_root = vec.get("recursive_root") or vec.get("root")
        lp = vec.get("leaf_preimages") or []
        good = (r == exp_root) and (pre is None or pre == leaves)
        if lp and pid and cd and can:
            good = good and [x.lower() for x in lp] == [y.hex() for y in pre]
        res["kat_reference"][vec.get("case_id") or str(len(res["kat_reference"]))] = {
            "leaves": len(leaves), "root_recomputed": r == exp_root,
            "leaf_recompute": (pre == leaves) if pre is not None else "NOT_APPLICABLE_NO_IDENTITIES",
            "stack_root_matches": vec.get("stack_root") in (None, exp_root), "match": good}
        kat_ok += 1 if good else 0
    res["kat_reference"]["_summary"] = {"vectors": len(v), "matched": kat_ok}
    (R / "GO_AND_BATCH_COMPARISON.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"records": {k: (x.get("status"), x.get("mismatches")) for k, x in res["records"].items()},
                      "batches": res["batches"]["_summary"], "membership": res["membership"]["_summary"],
                      "kat": res["kat_reference"]["_summary"]}, indent=2))


if __name__ == "__main__":
    main()