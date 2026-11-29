import hashlib, json, pathlib, subprocess, sys, zipfile

EXP = pathlib.Path(r"<EXTERNAL_WORKSPACE_BCJ-P04-R3>\experiments")
V24 = EXP / "v24"
R = V24 / "r1"
for d in ("raw/python", "raw/go", "build", "logs"):
    (R / d).mkdir(parents=True, exist_ok=True)
P03 = [p for p in EXP.rglob("BCJ_V19_P03_FINAL_QA_CLOSED_REVIEW.zip")][0]
R4 = [p for p in EXP.rglob("BCJ_V20_TARGETED_CORRECTIVE_CLOSURE_R4_REVIEW.zip")][0]
IN = V24 / "inputs"
PY = sys.executable
P2 = V24 / "phase2"


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def sh(a, cwd=None, timeout=900):
    p = subprocess.run(a, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "")[-2000:], (p.stderr or "")[-1500:]


def jl(b):
    return [json.loads(l) for l in b.decode().splitlines() if l.strip()]


def main():
    z = zipfile.ZipFile(P03)
    out = {"raw_copied": [], "python_batches": {}, "python_membership": {}}
    for p in (P2 / "go_in").glob("rec_*.jsonl"):
        (R / "raw/go" / p.name).write_bytes(p.read_bytes())
        out["raw_copied"].append(p.name)
    for p in (P2 / "go_out").glob("*.json*"):
        (R / "raw/go" / ("out_" + p.name)).write_bytes(p.read_bytes())
    pyout = sorted((P2).glob("out_*_py.jsonl")) + sorted((P2).glob("in_*_py.jsonl"))
    for p in pyout:
        (R / "raw/python" / p.name).write_bytes(p.read_bytes())
    # Python batch + membership replay (actual execution)
    bdir = R / "raw/batch_in"
    bdir.mkdir(exist_ok=True)
    keep = {}
    for n in z.namelist():
        if "e4_batch_" in n and n.endswith(".json"):
            d = json.loads(z.read(n))
            if isinstance(d, dict) and "batch_id" in d and "records" in d:
                keep.setdefault(d["batch_id"], n)
    e4exp = {r["batch_id"]: r for r in jl(z.read("results/P03/P03_E4_PYTHON_RESULTS.jsonl"))}
    roots = {r["batch_id"]: r for r in jl(z.read("results/P03/P03_E4_EXPECTED_ROOTS.jsonl"))}
    ok = 0
    for bid, n in sorted(keep.items()):
        payload = bdir / ("%s.json" % bid)
        payload.write_bytes(z.read(n))
        o = R / "raw/python" / ("batch_%s.json" % bid)
        rc, so, se = sh([PY, str(IN / "python/corrected_python_boo.py"), "commit", "--in", str(payload), "--out", str(o)])
        g = json.loads(o.read_text(encoding="utf-8")) if o.is_file() else {}
        e = e4exp.get(bid, {})
        leaves = g.get("leaf_digests") or []
        nodes = g.get("internal_nodes") or []
        good = (g.get("status") == e.get("status") and g.get("root") == e.get("root")
                and g.get("root") == roots.get(bid, {}).get("root")
                and g.get("leaf_count", len(leaves)) == len(leaves) == e.get("leaf_count", len(leaves)))
        out["python_batches"][bid] = {"rc": rc, "status": g.get("status"), "leaf_count": g.get("leaf_count"),
                                      "leaf_digests": len(leaves), "internal_nodes": len(nodes),
                                      "root": g.get("root"), "expected_root": e.get("root"),
                                      "expected_leaves": e.get("leaf_count"), "match": good}
        ok += 1 if good else 0
    out["python_batches"]["_summary"] = {"total": len(keep), "match": ok,
                                         "leaves": sum(v["leaf_count"] or 0 for k, v in out["python_batches"].items() if k != "_summary"),
                                         "nodes": sum(v["internal_nodes"] for k, v in out["python_batches"].items() if k != "_summary")}
    mok = 0
    mlist = [n for n in z.namelist() if "/r3b_" in n and n.endswith(".json")]
    for n in mlist:
        f = n.split("/")[-1]
        if "_py" in f or "_go" in f:
            continue
        payload = R / "raw/batch_in" / f
        payload.write_bytes(z.read(n))
        o = R / "raw/python" / ("mem_" + f)
        rc, so, se = sh([PY, str(IN / "python/corrected_python_boo.py"), "commit", "--in", str(payload), "--out", str(o)])
        g = json.loads(o.read_text(encoding="utf-8")) if o.is_file() else {}
        cand = [x for x in z.namelist() if f[:-5] in x and x.endswith("_py.json")]
        e = json.loads(z.read(cand[0])) if cand else {}
        keys = ("status", "root", "missing_required", "leaf_count", "admitted", "rejected", "abstained")
        diffs = {k: [e.get(k), g.get(k)] for k in keys if k in e and e.get(k) != g.get(k)}
        out["python_membership"][f[:-5]] = {"rc": rc, "status": g.get("status"), "match": not diffs and bool(e), "diffs": diffs}
        mok += 1 if (not diffs and e) else 0
    out["python_membership"]["_summary"] = {"total": len([k for k in out["python_membership"] if k != "_summary"]), "match": mok}
    (R / "TASK2_PYTHON_E4.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"batch": out["python_batches"]["_summary"], "membership": out["python_membership"]["_summary"],
                      "raw": len(out["raw_copied"])}, indent=2))


if __name__ == "__main__":
    main()