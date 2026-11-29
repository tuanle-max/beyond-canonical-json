import hashlib, json, pathlib, subprocess, sys, zipfile

EXP = pathlib.Path(r"<EXTERNAL_WORKSPACE_BCJ-P04-R3>\experiments")
V24 = EXP / "v24"
R = V24 / "r1"
IN = V24 / "inputs"
P03 = [p for p in EXP.rglob("BCJ_V19_P03_FINAL_QA_CLOSED_REVIEW.zip")][0]


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def sh(a, timeout=600):
    p = subprocess.run(a, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or ""), (p.stderr or "")


def main():
    import platform
    recs = {}
    arch = IN / "boo_r4_archived"
    if arch.is_file():
        rc, so, se = sh(["go", "version", "-m", str(arch)])
        recs["archived_r4_linux"] = {"sha256": sha(arch), "size": arch.stat().st_size,
                                     "go_version_m": so.strip(), "source": "R4 archive member boo_r4_linux_amd64",
                                     "note": "historical artifact; source revision not established"}
    win = IN / "go/boo_v24.exe"
    if win.is_file():
        rc, so, se = sh(["go", "version", "-m", str(win)])
        recs["windows_rebuild"] = {"sha256": sha(win), "size": win.stat().st_size, "go_version_m": so.strip(),
                                   "execution": "BLOCKED by host Application Control policy",
                                   "command": "go build -o boo_v24.exe . (GOTOOLCHAIN=local, go1.27.3 windows/amd64)"}
    lin = IN / "go/boo_v24_linux"
    if lin.is_file():
        rc, so, se = sh(["go", "version", "-m", str(lin)])
        recs["linux_container_rebuild"] = {"sha256": sha(lin), "size": lin.stat().st_size, "go_version_m": so.strip(),
                                          "image": "golang:1.23.12 (pulled digest sha256:60deed95d3888cc5e4d9ff8a10c54e5edc008c6ae3fba6187be6fb592e19e8c0)",
                                          "local_image_digest_1_23_bookworm": "sha256:167053a2bb901972bf2c1611f8f52c44d5fe7e762e5cab213708d82c421614db",
                                          "command": "docker run --rm -v ...:/w -w /w/inputs/go golang:1.23.12 sh -c 'go build -o boo_v24_linux .'",
                                          "env": {"CGO_ENABLED": "0 (default in official golang image)"},
                                          "host": platform.platform()}
    for name, p in (("python_source", IN / "python/corrected_python_boo.py"), ("go_source", IN / "go/main.go"),
                    ("go_mod", IN / "go/go.mod"), ("go_sum", IN / "go/go.sum")):
        if p.is_file():
            recs[name] = {"sha256": sha(p), "size": p.stat().st_size}
    (R / "build/BUILD_RECORDS.json").write_text(json.dumps(recs, indent=2) + "\n", encoding="utf-8")
    z = zipfile.ZipFile(P03)
    vecs = [json.loads(l) for l in z.read("results/P02/COMMITMENT_V3_KAT.P03FINAL.jsonl").decode().splitlines() if l.strip()]


    def node(a, b):
        return hashlib.sha256(b"\x01" + a + b).digest()


    results = {}
    fails = 0
    for v in vecs:
        cid = v.get("case_id")
        pid, cd = v["semantic_profile_digest"], v["construction_digest"]
        can = [bytes.fromhex(x) for x in v["canonical_bytes_hex"]]
        lps = [bytes.fromhex(x) for x in v["leaf_preimages"]]
        lds = [bytes.fromhex(x) for x in v["leaf_digests"]]
        exp_nodes = v.get("internal_nodes") or []
        pre = [b"\x00\x03" + bytes.fromhex(pid) + bytes.fromhex(cd) + c for c in can]
        leaves = [hashlib.sha256(p).digest() for p in pre]
        tree = []

        def rec(ls):
            if len(ls) == 1:
                return ls[0]
            k = 1
            while k * 2 < len(ls):
                k *= 2
            L, Rr = rec(ls[:k]), rec(ls[k:])
            tree.append(hashlib.sha256(b"\x01" + L + Rr).hexdigest())
            return node(L, Rr)

        root = rec(leaves) if leaves else hashlib.sha256(b"\x02\x00").digest()
        empty_ok = True
        if not leaves:
            empty_ok = (v.get("empty_root_preimage") == "0200"
                        and hashlib.sha256(bytes.fromhex("0200")).hexdigest() == v["recursive_root"])
        nodes_ok = [x.get("digest") for x in exp_nodes] == [tree[i] for i in range(len(exp_nodes))] if exp_nodes else None
        ok = (pre == lps and leaves == lds and root.hex() == v["recursive_root"] == v.get("stack_root")
              and empty_ok and (nodes_ok is not False)
              and len(v.get("ordered_record_ids", [])) == len(can))
        results[cid] = {"leaves": len(leaves), "preimages_ok": pre == lps, "digests_ok": leaves == lds,
                        "root_ok": root.hex() == v["recursive_root"], "stack_ok": v.get("stack_root") == v["recursive_root"],
                        "nodes_ok": nodes_ok, "empty_ok": empty_ok, "match": ok}
        fails += 0 if ok else 1
    (R / "build/KAT_REFERENCE.json").write_text(json.dumps({"vectors": len(vecs), "failures": fails, "results": results},
                                                            indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"builds": list(recs), "kat": {"vectors": len(vecs), "failures": fails}}, indent=2))


if __name__ == "__main__":
    main()