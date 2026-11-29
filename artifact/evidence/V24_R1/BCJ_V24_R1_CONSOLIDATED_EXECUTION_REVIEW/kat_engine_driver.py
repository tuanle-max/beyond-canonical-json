import hashlib, json, pathlib, subprocess, sys, zipfile
from decimal import Decimal

EXP = pathlib.Path(r"<EXTERNAL_WORKSPACE_BCJ-P04-R3>\experiments")
V24 = EXP / "v24"
R = V24 / "r1" / "kat_engine"
(R / "in").mkdir(parents=True, exist_ok=True)
(R / "out").mkdir(exist_ok=True)
P03 = [p for p in EXP.rglob("BCJ_V19_P03_FINAL_QA_CLOSED_REVIEW.zip")][0]
PY = sys.executable
REG = {"USD": 2, "EUR": 2, "VND": 0}


def sh(a, timeout=900):
    p = subprocess.run(a, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout or "", p.stderr or ""


def raw_of(typed):
    scale = REG[typed["cur"]]
    minor = int(typed["minor"])
    sign = "-" if minor < 0 else ""
    q = Decimal(abs(minor)).scaleb(-scale)
    amt = ("%s%%.%df" % (sign, scale)) % q if scale else sign + str(abs(minor))
    rec = {"event_id": typed["eid"], "timestamp": int(typed["t"]), "amount": amt,
           "currency": typed["cur"], "scale": scale, "beneficiary_code": typed["bc"]}
    if typed.get("ref") is not None:
        rec["obligation_ref"] = typed["ref"]
    return rec


def main():
    z = zipfile.ZipFile(P03)
    vecs = [json.loads(l) for l in z.read("results/P02/COMMITMENT_V3_KAT.P03FINAL.jsonl").decode().splitlines() if l.strip()]
    import base64
    plan = {"vectors": len(vecs), "mapped": 0, "unmapped": [], "engine": {}}
    adj = []
    commits = []
    for v in vecs:
        cid = v["case_id"]
        typed = [json.loads(bytes.fromhex(c).decode()) for c in v["canonical_bytes_hex"]]
        recs = [raw_of(t) for t in typed]
        plan["mapped"] += 1
        for i, r in enumerate(recs):
            adj.append({"record_id": "%s#%d" % (cid, i), "raw_b64": base64.b64encode(json.dumps(r).encode()).decode(),
                        "pid_sem": v["semantic_profile_digest"], "construction_digest": v["construction_digest"],
                        "_expected": v["canonical_bytes_hex"][i]})
        payload = {"batch_id": cid, "pid_sem": v["semantic_profile_digest"],
                   "construction_digest": v["construction_digest"],
                   "records": [{"record_id": "%s#%d" % (cid, i), "raw_b64": base64.b64encode(json.dumps(r).encode()).decode()}
                               for i, r in enumerate(recs)]}
        commits.append(payload)
    (R / "in/adj.jsonl").write_text("".join(json.dumps({k: x[k] for k in ("record_id", "raw_b64", "pid_sem", "construction_digest")}) + "\n" for x in adj), encoding="utf-8", newline="\n")
    for p in commits:
        (R / "in" / ("commit_%s.json" % p["batch_id"])).write_text(json.dumps(p), encoding="utf-8", newline="\n")
    rc, so, se = sh([PY, str(V24 / "inputs/python/corrected_python_boo.py"), "adjudicate", "--in", str(R / "in/adj.jsonl"), "--out", str(R / "out/py_adj.jsonl")])
    plan["engine"]["python_adj_rc"] = rc
    got = {x["record_id"]: x for x in (json.loads(l) for l in (R / "out/py_adj.jsonl").read_text().splitlines())}
    canon_ok = sum(1 for a in adj if got.get(a["record_id"], {}).get("canonical_bytes_hex") == a["_expected"]
                   or got.get(a["record_id"], {}).get("canonical_hex") == a["_expected"])
    plan["engine"]["python_canonical_match"] = [canon_ok, len(adj)]
    roots = []
    for p in commits:
        o = R / "out" / ("py_%s.json" % p["batch_id"])
        rc, so, se = sh([PY, str(V24 / "inputs/python/corrected_python_boo.py"), "commit", "--in", str(R / "in" / ("commit_%s.json" % p["batch_id"])), "--out", str(o)])
        g = json.loads(o.read_text(encoding="utf-8")) if o.is_file() else {}
        exp = next(v for v in vecs if v["case_id"] == p["batch_id"])
        roots.append({"case": p["batch_id"], "rc": rc, "root": g.get("root"), "expected": exp["recursive_root"],
                      "match": g.get("root") == exp["recursive_root"]})
    plan["engine"]["python_roots"] = {"total": len(roots), "match": sum(1 for r in roots if r["match"])}
    plan["python_root_detail"] = roots
    (R / "KAT_ENGINE_PY.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"mapped": plan["mapped"], "python_canon": plan["engine"]["python_canonical_match"],
                      "python_roots": plan["engine"]["python_roots"]}, indent=2))


if __name__ == "__main__":
    main()