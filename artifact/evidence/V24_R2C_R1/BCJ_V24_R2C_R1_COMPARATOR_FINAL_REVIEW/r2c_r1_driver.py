"""BCJ-V24-R2C-R1: generate corrected comparator (surgical fixes), run 788 occurrences, aggregate, package."""
import difflib
import hashlib
import json
import pathlib
import shutil
import sys
import time
import traceback
import zipfile

R = pathlib.Path(r".")
V24 = R / "BCJ-P04-R3/experiments/v24"
ORIG = V24 / "r2c"
HERE = V24 / "r2c_r1"
E = R / "BCJ-P04-R3/experiments"
RUN_ID = "BCJ-V24-R2C-R1-COMPARATOR"
NAME = "BCJ_V24_R2C_R1_COMPARATOR_FINAL_REVIEW"
Z = E / (NAME + ".zip")
PID = "caa2f3e561edbac1f73ec2926bea8009cce176ba8b8c7f900ebc7e8de454b429"
CD = "d1e46eb5c6e0688b03c085ce5ed83ba134fffc6638a5fc0df8ed143b12aaf91d"
sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
jl = lambda p: [json.loads(l) for l in pathlib.Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]
SUITES = {"E1": 630, "E2": 31, "E3": 71, "E3A_R4a": 21, "TEMPORAL": 13, "R5": 18, "R5A": 4}

for d in ("frozen", "evidence", "logs", "comparator"):
    (HERE / d).mkdir(parents=True, exist_ok=True)
for f, rel in [("conv_engine.py", "comparator/conv_engine_r0.py"), ("RULE_COVERAGE.md", "comparator/RULE_COVERAGE_r0.md"),
               ("requirements.lock", "comparator/requirements.lock"), ("AGGREGATION.json", "evidence/r2c_r0_AGGREGATION.json"),
               ("raw_observations.jsonl", "evidence/r2c_r0_raw_observations.jsonl"),
               ("EXECUTION_LOCK.json", "evidence/r2c_r0_EXECUTION_LOCK.json")]:
    shutil.copy2(ORIG / f, HERE / rel)

SRC = (ORIG / "conv_engine.py").read_text(encoding="utf-8")
FIX = []
FIX.append(('''    try:
        obj = json.loads(text, object_pairs_hook=_dup_hook,
                         parse_constant=lambda c: (_ for _ in ()).throw(Reject("JSON_MALFORMED")))''',
            '''    try:
        obj = json.loads(text, object_pairs_hook=_dup_hook, parse_float=lambda s: ("dec", s), parse_int=int,
                         parse_constant=lambda c: (_ for _ in ()).throw(Reject("JSON_MALFORMED")))  # F-R2C-01'''))
FIX.append(('ISO_RE = re.compile(r"^(\\d{4})-(\\d{2})-(\\d{2})[T ](\\d{2}):(\\d{2}):(\\d{2})(?:\\.(\\d{1,6}))?(Z|[+-]\\d{2}:\\d{2})$")',
            'ISO_RE = re.compile(r"^(\\d{4})-(\\d{2})-(\\d{2})[T ](\\d{2}):(\\d{2}):(\\d{2})(?:\\.(\\d{1,6}))?(Z|[+-]\\d{2}:\\d{2})?\\Z")  # F-R2C-03'))
FIX.append(('''def _alias(obj, primary, alias, missing):
    a = obj.get(primary, KeyError)
    b = obj.get(alias, KeyError)
    if a is KeyError and b is KeyError:
        raise Abstain(missing)
    if a is KeyError or b is KeyError:
        return b if a is KeyError else a
    if a != b:
        raise Reject("ALIAS_CONFLICT")
    return a''',
            '''def _alias(obj, primary, alias, missing, normalize=None):
    """F-R2C-02: every supplied alias is validated independently, then compared after normalization."""
    pairs = [(k, obj[k]) for k in (primary, alias) if k in obj]
    if not pairs:
        raise Abstain(missing)
    vals = []
    for k, v in pairs:
        vals.append(normalize(k, v) if normalize else v)
    if len(vals) == 2 and vals[0] != vals[1]:
        raise Reject("ALIAS_CONFLICT")
    return vals[0]'''))
FIX.append(('''def _norm_currency(obj):
    v = _alias(obj, "currency", "cur", "MISSING_CURRENCY")
    if not isinstance(v, str):
        raise Reject("FIELD_TYPE_MALFORMED")
    if not re.match(r"^[A-Z]{3}$", v) or v not in REGISTRY:
        raise Reject("UNSUPPORTED_CURRENCY")
    return v''',
            '''def _cur_validate(_k, v):
    if not isinstance(v, str):
        raise Reject("FIELD_TYPE_MALFORMED")
    if not re.match(r"^[A-Z]{3}\\Z", v) or v not in REGISTRY:
        raise Reject("UNSUPPORTED_CURRENCY")
    return v


def _norm_currency(obj):
    return _alias(obj, "currency", "cur", "MISSING_CURRENCY", _cur_validate)'''))
FIX.append(('''def _norm_beneficiary(obj):
    v = _alias(obj, "beneficiary_code", "beneficiary", "MISSING_BENEFICIARY")
    if v is None:
        raise Abstain("MISSING_BENEFICIARY")
    if not isinstance(v, str):
        raise Reject("FIELD_TYPE_MALFORMED")
    n = _nfc_ok(v)
    if n == "":
        raise Reject("FIELD_TYPE_MALFORMED")
    return n''',
            '''def _ben_validate(_k, v):
    if v is None:
        raise Abstain("MISSING_BENEFICIARY")
    if not isinstance(v, str):
        raise Reject("FIELD_TYPE_MALFORMED")
    n = _nfc_ok(v)
    if n == "":
        raise Reject("FIELD_TYPE_MALFORMED")
    return n


def _norm_beneficiary(obj):
    return _alias(obj, "beneficiary_code", "beneficiary", "MISSING_BENEFICIARY", _ben_validate)'''))
FIX.append(('''    v = obj["amount"]
    if isinstance(v, bool):
        raise Reject("AMOUNT_MALFORMED")
    if isinstance(v, str):
        s = v
        if s.startswith("-"):
            raise Reject("NEGATIVE_AMOUNT")
        if len(s) > 24 or not DECIMAL_RE.match(s):
            raise Reject("AMOUNT_MALFORMED")
    elif isinstance(v, int):
        if v < 0:
            raise Reject("NEGATIVE_AMOUNT")
        s = str(v)
        if len(s) > 16:
            raise Reject("AMOUNT_MALFORMED")
    else:
        raise Reject("AMOUNT_MALFORMED")''',
            '''    v = obj["amount"]
    if isinstance(v, bool):
        raise Reject("AMOUNT_MALFORMED")
    if isinstance(v, tuple):                      # F-R2C-01: exact decimal JSON token, never binary float
        s = v[1]
        if "e" in s or "E" in s:
            raise Reject("AMOUNT_MALFORMED")
    elif isinstance(v, str):
        s = v
        if "e" in s or "E" in s:
            raise Reject("AMOUNT_MALFORMED")
    elif isinstance(v, int):
        s = str(v)
        if len(s.lstrip("-")) > 16:
            raise Reject("AMOUNT_MALFORMED")
    else:
        raise Reject("AMOUNT_MALFORMED")
    if s.startswith("-"):
        raise Reject("NEGATIVE_AMOUNT")
    if len(s) > 24:
        raise Reject("AMOUNT_MALFORMED")
    m = DECIMAL_RE.match(s)
    if not m or m.group(0) != s:                  # F-R2C-04: full-string lexical bound
        raise Reject("AMOUNT_MALFORMED")
    if len(m.group(1)) > 16 or len(m.group(2) or "") > 6:
        raise Reject("AMOUNT_MALFORMED")'''))
FIX.append(('''def ordered_multiset_root(leaf_hexes):
    """Ordered-multiset commitment over admitted leaves (repeated leaf == extra occurrence)."""
    if not leaf_hexes:
        return None''',
            '''def ordered_multiset_root(leaf_hexes):
    """Ordered-multiset commitment over admitted leaves (repeated leaf == extra occurrence)."""
    if not leaf_hexes:                             # F-R2C-05: normative empty root
        return hashlib.sha256(b"\\x02\\x00").hexdigest()'''))

for old, new in FIX:
    assert SRC.count(old) == 1, old[:70]
    SRC = SRC.replace(old, new)
SRC = SRC.replace('"""R2C conventional comparator', '"""R2C-R1 corrected conventional comparator', 1)
(HERE / "comparator/conv_engine.py").write_text(SRC, encoding="utf-8", newline="\n")
diff = "\n".join(difflib.unified_diff((ORIG / "conv_engine.py").read_text(encoding="utf-8").splitlines(),
                                     SRC.splitlines(), "r2c/conv_engine.py", "r2c_r1/conv_engine.py",
                                     lineterm="", n=1)) + "\n"
(HERE / "comparator/conv_engine.corrections.diff").write_text(diff, encoding="utf-8")
sys.path.insert(0, str(HERE / "comparator"))
import conv_engine as ce  # noqa: E402

INP = V24 / "r1/raw/python"
KATIN = V24 / "r1/kat_engine/in"
KATPY = V24 / "r1/kat_engine/out"
E1ORACLE = R / "BCJ-P04-R3/experiments/v19/results/P02/J01_INDEPENDENT_EXPECTED.R4A.jsonl"


def build_occurrences():
    rows = []
    for suite, fn, n in (("E1", "in_E1_py.jsonl", 630), ("E2", "in_E2_py.jsonl", 31), ("E3", "in_E3_py.jsonl", 71),
                         ("E3A_R4a", "in_E3A_py.jsonl", 21), ("TEMPORAL", "in_TEMPORAL_py.jsonl", 13),
                         ("R5", "in_R5_py.jsonl", 18), ("R5A", "in_R5A_py.jsonl", 4)):
        recs = jl(INP / fn)
        assert len(recs) == n, (suite, len(recs), n)
        for r in recs:
            rows.append({"suite": suite, "occurrence_id": suite + ":" + r["record_id"],
                         "source_record_id": r["record_id"], "raw_b64": r["raw_b64"]})
    return rows


def preflight(occ):
    err = []
    if len(occ) != 788 or len({o["occurrence_id"] for o in occ}) != 788:
        err.append("require 788 unique occurrences, got %d" % len(occ))
    for s, n in SUITES.items():
        got = sum(1 for o in occ if o["suite"] == s)
        if got != n:
            err.append("suite %s expected %d got %d" % (s, n, got))
    if sha(R / "BCJ-P04-R3/experiments/v24/inputs/python/corrected_python_boo.py") != \
            "d9788bf5ce7b51095773e17574c8a8338f70c169f8608cc623c7055188ff1afe":
        err.append("repaired reference engine identity mismatch")
    return err


def run_kats():
    out = {}
    for f in sorted(KATIN.glob("commit_*.json")):
        name = f.stem.replace("commit_", "")
        batch = json.loads(f.read_text(encoding="utf-8"))
        py = json.loads((KATPY / ("py_" + name + ".json")).read_text(encoding="utf-8"))
        leaves, adm, rej = [], [], []
        for r in batch.get("records", []):
            payload = __import__("base64").b64decode(r["raw_b64"])
            res = ce.adjudicate(payload)
            if res["admission"] == "ACCEPT":
                leaves.append(ce.leaf_digest(res["canonical_bytes"], batch["pid_sem"], batch["construction_digest"]))
                adm.append(r["record_id"])
            else:
                rej.append(r["record_id"])
        root = ce.ordered_multiset_root(leaves)
        out[name] = {"vector": f.name, "records": len(batch.get("records", [])), "admitted": adm,
                     "rejected": rej, "leaf_digests": leaves, "computed_root": root,
                     "reference_root": py.get("root"), "root_match": root == py.get("root"),
                     "reference_leaf_digests": py.get("leaf_digests"),
                     "leaves_match": leaves == (py.get("leaf_digests") or []),
                     "empty_root_value": ce.ordered_multiset_root([]),
                     "empty_root_normative": ce.ordered_multiset_root([]) == py.get("root"),
                     "duplicate_multiplicity": name == "duplicate",
                     "notes": "comparator commitment path only; not a membership-enforcement test"}
    (HERE / "KAT_RESULTS.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


def lock_files():
    ref = V24 / "r1/raw/python"
    return {"comparator": sha(HERE / "comparator/conv_engine.py"),
            "schema_document": "embedded JSON Schema Draft 2020-12 in comparator/conv_engine.py",
            "rule_coverage": sha(HERE / "comparator/RULE_COVERAGE.md"),
            "dependencies": sha(HERE / "comparator/requirements.lock"),
            "corrections_diff": sha(HERE / "comparator/conv_engine.corrections.diff"),
            "occurrences": sha(HERE / "frozen/occurrences.jsonl"),
            "driver": sha(pathlib.Path(__file__).resolve()),
            "e1_oracle": sha(E1ORACLE),
            "suite_inputs": {s: sha(ref / f) for s, f in (("E1", "in_E1_py.jsonl"), ("E2", "in_E2_py.jsonl"),
                                                         ("E3", "in_E3_py.jsonl"), ("E3A_R4a", "in_E3A_py.jsonl"),
                                                         ("TEMPORAL", "in_TEMPORAL_py.jsonl"),
                                                         ("R5", "in_R5_py.jsonl"), ("R5A", "in_R5A_py.jsonl"))},
            "repaired_reference": {"path": "v24/inputs/python/corrected_python_boo.py",
                                   "sha256": sha(V24 / "inputs/python/corrected_python_boo.py")}}


def make_lock():
    import importlib.metadata as md
    import rfc8785
    files = lock_files()
    runtime = {"python": ".".join(map(str, sys.version_info[:3])),
               "unicode": __import__("unicodedata").unidata_version,
               "rfc8785": rfc8785.__version__, "jsonschema": md.version("jsonschema")}
    locked = {"run_id": RUN_ID, "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "files": files, "identities": {"pid_sem": PID, "construction_digest": CD},
              "loaded_module": {"conv_engine": ce.__file__}, "runtime": runtime,
              "configuration": {"occurrences": 788, "suites": SUITES, "kat_vectors": 10,
                                "run_id": RUN_ID, "relative_paths": True}}
    locked["lock_digest"] = hashlib.sha256(json.dumps({"files": files, "identities": locked["identities"],
                                                       "runtime": runtime}, sort_keys=True).encode()).hexdigest()
    p = HERE / "EXECUTION_LOCK.json"
    if p.is_file():
        raise SystemExit("execution lock already exists; refusing to overwrite")
    p.write_text(json.dumps(locked, indent=2) + "\n", encoding="utf-8")
    return locked


def measure(lock, occ):
    out = HERE / "raw_observations.jsonl"
    if out.exists():
        raise SystemExit("REFUSING to overwrite existing measured output: %s" % out)
    fh = out.open("x", encoding="utf-8")
    n = errn = 0
    for o in occ:
        payload = __import__("base64").b64decode(o["raw_b64"])
        st = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        t1 = time.perf_counter()
        try:
            r = ce.adjudicate(payload)
            err = None
        except Exception as e:
            errn += 1
            r = {"admission": "INTERNAL_ERROR", "reason_code": "RUNTIME_ERROR", "typed": None,
                 "canonical_bytes": None, "canonical_sha256": None, "schema_errors": []}
            err = {"type": type(e).__name__, "message": str(e)[:400], "traceback": traceback.format_exc()[-900:]}
        canon = r.get("canonical_bytes")
        obs = {"run_id": lock["run_id"], "execution_lock_digest": lock["lock_digest"],
               "suite": o["suite"], "occurrence_id": o["occurrence_id"],
               "source_record_id": o["source_record_id"],
               "raw_input_sha256": hashlib.sha256(payload).hexdigest(),
               "admission": r.get("admission"), "reason_code": r.get("reason_code"),
               "typed_normalized": r.get("typed"),
               "canonical_bytes_hex": canon.hex() if canon else None,
               "canonical_sha256": r.get("canonical_sha256"),
               "leaf_digest": (ce.leaf_digest(canon, PID, CD) if (canon and r.get("admission") == "ACCEPT") else None),
               "schema_validation_result": ("PASS" if not r.get("schema_errors") else
                                            "FAIL:" + ",".join(sorted(set(r["schema_errors"])))),
               "runtime_error": bool(err), "timeout": False, "error": err,
               "start_utc": st, "end_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "wall_us": round((time.perf_counter() - t1) * 1e6, 1), "exit_code": 0}
        fh.write(json.dumps(obs, sort_keys=True) + "\n")
        fh.flush()
        n += 1
    fh.close()
    return n, errn


def aggregate():
    raw = jl(HERE / "raw_observations.jsonl")
    obs = {r["occurrence_id"]: r for r in raw}
    orc = {(e["case_id"] + ":" + e["leg_id"]): e for e in jl(E1ORACLE)}
    ref = {}
    for suite, fn in (("E1", "out_E1_py.jsonl"), ("E2", "out_E2_py.jsonl"), ("E3", "out_E3_py.jsonl"),
                      ("E3A_R4a", "out_E3A_py.jsonl"), ("TEMPORAL", "out_TEMPORAL_py.jsonl"),
                      ("R5", "out_R5_py.jsonl"), ("R5A", "out_R5A_py.jsonl")):
        for r in jl(V24 / "r1/raw/python" / fn):
            ref[suite + ":" + r["record_id"]] = r
    per_suite, disagreements = {}, []
    for s in SUITES:
        keys = [k for k in obs if obs[k]["suite"] == s]
        row = {"occurrences": len(keys)}
        if s == "E1":
            ok_adm = ok_re = ok_can = ok_typed = 0
            for k in keys:
                e = orc.get(k.split(":", 1)[1])
                if not e:
                    continue
                r = obs[k]
                ok_adm += r["admission"] == e["expected_admission"]
                ok_re += r["reason_code"] == e["expected_reason_code"]
                if e["expected_admission"] == "ACCEPT":
                    ok_can += r["canonical_sha256"] == e["expected_canonical_sha256"]
                    ok_typed += r["typed_normalized"] == e["expected_business_object"]
            row.update({"normative_oracle": True, "admission_agreement": [ok_adm, len(keys)],
                        "reason_agreement": [ok_re, len(keys)], "canonical_agreement": [ok_can, 600],
                        "typed_agreement": [ok_typed, 600]})
        else:
            row.update({"normative_oracle": False,
                        "note": "no frozen normative oracle file exists for this suite; compared against the "
                                "repaired-engine reference outputs only"})
        a = c = t = 0
        for k in keys:
            x = ref.get(k)
            if not x:
                continue
            r = obs[k]
            adm_ref = x.get("admission")
            a += r["admission"] == adm_ref
            if r["admission"] == "ACCEPT" and adm_ref == "ACCEPT":
                c += r["canonical_sha256"] == x.get("canonical_sha256")
                t += r["typed_normalized"] == x.get("typed_business_object")
            if r["admission"] != adm_ref or (r["admission"] == "ACCEPT" and adm_ref == "ACCEPT"
                                             and r["canonical_sha256"] != x.get("canonical_sha256")):
                disagreements.append({"occurrence_id": k, "suite": s, "comparator": r["admission"],
                                      "comparator_reason": r["reason_code"], "reference": adm_ref,
                                      "reference_reason": x.get("reason_code")})
        row.update({"reference_admission_agreement": [a, len(keys)], "reference_canonical_agreement": c,
                    "reference_typed_agreement": t})
        per_suite[s] = row
    canon_ok = sum(1 for r in raw if r["canonical_bytes_hex"] and
                   hashlib.sha256(bytes.fromhex(r["canonical_bytes_hex"])).hexdigest() == r["canonical_sha256"])
    leaf_ok = sum(1 for r in raw if r["leaf_digest"] and
                  hashlib.sha256(b"\x00\x03" + bytes.fromhex(PID) + bytes.fromhex(CD) +
                                 bytes.fromhex(r["canonical_bytes_hex"])).hexdigest() == r["leaf_digest"])
    agg = {"observations": len(raw), "unique_occurrences": len(obs), "suites": per_suite,
           "runtime_failures": sum(1 for r in raw if r.get("runtime_error")),
           "canonical_recomputed_ok": canon_ok, "leaf_recomputed_ok": leaf_ok,
           "commitment_absent_when_not_admitted": all(
               (r["canonical_sha256"] is None and r["leaf_digest"] is None)
               for r in raw if r["admission"] != "ACCEPT"),
           "disagreements": disagreements[:60], "disagreement_count": len(disagreements),
           "occurrence_id_set_matches_frozen": set(obs) == {o["occurrence_id"] for o in jl(HERE / "frozen/occurrences.jsonl")}}
    return agg


def e1_pair_metrics():
    raw = [r for r in jl(HERE / "raw_observations.jsonl") if r["suite"] == "E1"]
    kinds = {c["case_id"]: c["kind"] for c in json.loads(
        (R / "BCJ-P04-R3/experiments/v19/results/P02/J01_SOURCE_CORPUS.json").read_text(encoding="utf-8"))["cases"]}
    units = {}
    for r in raw:
        rid = r["source_record_id"]
        units.setdefault(rid.split(":")[0], []).append(r)
    eq = ne = eq_ok = ne_ok = eq_can = collapse = 0
    for cid, legs in units.items():
        kind = kinds.get(cid)
        if kind == "ambiguous":
            continue
        a = next((x for x in legs if x["source_record_id"].endswith(":A")), None)
        b = next((x for x in legs if x["source_record_id"].endswith(":B")), None)
        ta = (a or {}).get("typed_normalized")
        tb = (b or {}).get("typed_normalized")
        ca, cb = (a or {}).get("canonical_sha256"), (b or {}).get("canonical_sha256")
        both = ta is not None and tb is not None
        equal = both and ta == tb
        if kind == "equivalent":
            eq += 1
            eq_ok += 1 if equal else 0
            eq_can += 1 if (ca and ca == cb) else 0
        else:
            ne += 1
            ne_ok += 1 if (both and not equal) else 0
            collapse += 1 if equal else 0
    amb = [r for r in raw if kinds.get(r["source_record_id"].split(":")[0]) == "ambiguous"]
    return {"units": len(units), "equivalent_pairs": [eq_ok, eq], "equivalent_pairs_canonical_equal": [eq_can, eq],
            "distinct_pairs": [ne_ok, ne], "unsafe_semantic_collapse": [collapse, ne],
            "ambiguous_units": len(amb),
            "ambiguous_abstained": sum(1 for r in amb if r["admission"] == "ABSTAIN_UNDERSPECIFIED")}


def original_e1_restatement():
    o = jl(ORIG / "raw_observations.jsonl")
    orc = {(e["case_id"] + ":" + e["leg_id"]): e for e in jl(E1ORACLE)}
    adm = sum(1 for r in o if r["admission"] == orc[r["occurrence_id"]]["expected_admission"])
    can = sum(1 for r in o if r["occurrence_id"] in orc and r["admission"] == "ACCEPT"
              and r["canonical_sha256"] == orc[r["occurrence_id"]]["expected_canonical_sha256"])
    return {"source": "preserved R2C raw observations (read-only)", "occurrences": len(o),
            "admission_agreement": [adm, len(o)], "canonical_agreement": [can, 600]}


if __name__ == "__main__":
    t0 = time.time()
    occ = build_occurrences()
    (HERE / "frozen").mkdir(exist_ok=True)
    (HERE / "frozen/occurrences.jsonl").write_text(
        "".join(json.dumps(o, sort_keys=True) + "\n" for o in occ), encoding="utf-8", newline="\n")
    errs = preflight(occ)
    log = {"preflight_errors": errs, "occurrences": len(occ), "suites": SUITES,
           "comparator_sha256": sha(HERE / "comparator/conv_engine.py"),
           "diff_sha256": sha(HERE / "comparator/conv_engine.corrections.diff")}
    print(json.dumps(log), flush=True)
    if errs:
        print(json.dumps({"FATAL": "preflight failed"}), flush=True)
        sys.exit(2)
    (HERE / "PREFLIGHT.json").write_text(json.dumps({"errors": errs, "ok": True, "info": log}, indent=2) + "\n",
                                         encoding="utf-8")
    kats = run_kats()
    print(json.dumps({"kat_root_matches": {k: v["root_match"] for k, v in kats.items()},
                      "empty_root_normative": {k: v["empty_root_normative"] for k, v in kats.items()}}, indent=1),
          flush=True)
    lock = make_lock()
    print(json.dumps({"lock": lock["lock_digest"]}), flush=True)
    n, errn = measure(lock, occ)
    print(json.dumps({"observations": n, "runtime_errors": errn, "elapsed_s": round(time.time() - t0, 2)}), flush=True)
    agg = aggregate()
    agg["e1_pair_level"] = e1_pair_metrics()
    agg["original_r2c_e1"] = original_e1_restatement()
    agg["run_id"], agg["lock_digest"] = lock["run_id"], lock["lock_digest"]
    agg["kat"] = {k: {"root_match": v["root_match"], "leaves_match": v["leaves_match"],
                      "computed_root": v["computed_root"], "reference_root": v["reference_root"],
                      "empty_root_normative": v["empty_root_normative"]} for k, v in kats.items()}
    (HERE / "AGGREGATION.json").write_text(json.dumps(agg, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"suites": {k: {"n": v["occurrences"], "ref_adm": v["reference_admission_agreement"],
                                     "ref_can": v["reference_canonical_agreement"]}
                                 for k, v in agg["suites"].items()},
                      "disagreements": agg["disagreement_count"], "pair": agg["e1_pair_level"],
                      "canon_ok": agg["canonical_recomputed_ok"], "leaf_ok": agg["leaf_recomputed_ok"]}, indent=1))
    sys.exit(0 if (n == 788 and errn == 0) else 5)






