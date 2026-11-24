"""Strengthened P03 preflight verifier. Exit 0 all pass, 1 fail. Read-only; no permissive defaults."""
import json, hashlib, base64, sys, pathlib
import rfc8785

BASE = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent
ROOT = BASE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
F = {}


def chk(n, c):
    F[n] = bool(c)


def lf(p):
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def bsha(b):
    return hashlib.sha256(b).hexdigest()


# lock REQUIRED and non-empty
lp = BASE / "ORACLE_LOCK.P03FINAL.CANDIDATE.json"
chk("lock_exists", lp.exists())
LK = json.loads(lp.read_text(encoding="utf-8")) if lp.exists() else {}
arts = LK.get("artifacts", {})
chk("lock_artifact_map_nonempty", len(arts) > 0)
chk("lock_artifacts_all_present_and_match", all((BASE / n).exists() and lf(BASE / n) == h for n, h in arts.items()))
chk("lock_no_selfref", "ORACLE_LOCK.P03FINAL.CANDIDATE.json" not in arts)

# semantic manifest + pid + construction
MAN = json.loads((BASE / "semantic_manifest_v2.R4.CANDIDATE.json").read_text(encoding="utf-8"))
chk("manifest_artifacts_match", all((BASE / a["path"]).exists() and lf(BASE / a["path"]) == a["sha256"]
                                    for a in MAN["normative_artifacts"].values()))
pid = hashlib.sha256(rfc8785.dumps(MAN)).hexdigest()
chk("pid_matches_lock", pid == LK["candidate_pid_sem_v2"])
CONS = json.loads((BASE / "construction_manifest_v3.R4.CANDIDATE.json").read_text(encoding="utf-8"))
cd = hashlib.sha256(rfc8785.dumps(CONS)).hexdigest()
chk("cd_matches_lock", cd == LK["candidate_construction_digest"])

# J01 independent expected: digests + exact counts + canonical digests
exp = [json.loads(l) for l in (BASE / "J01_INDEPENDENT_EXPECTED.R4A.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
chk("legs_exact_630", len(exp) == 630)
adm = {}
for e in exp:
    adm[e["expected_admission"]] = adm.get(e["expected_admission"], 0) + 1
chk("admission_counts_600_30", adm.get("ACCEPT") == 600 and adm.get("ABSTAIN_UNDERSPECIFIED") == 30)
chk("reconstructed_input_digests", all(bsha(base64.b64decode(e["reconstructed_input_b64"])) == e["input_sha256"] for e in exp))
chk("expected_canonical_digests", all(bsha(base64.b64decode(e["expected_canonical_bytes_b64"])) == e["expected_canonical_sha256"]
                                      for e in exp if e["expected_canonical_bytes_b64"]))
pairs = [l for l in (BASE / "J01_INDEPENDENT_PAIR_REGISTER.R4A.csv").read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
chk("pair_register_300", len(pairs) == 300)

# replay R4 71 + R4a 21 against repaired oracle
import r4a_oracle
def replay(fn):
    rows = [json.loads(l) for l in (BASE / fn).read_text(encoding="utf-8").splitlines() if l.strip()]
    ok = True
    for e in rows:
        raw = base64.b64decode(e["input_b64"])
        o = r4a_oracle.adjudicate(raw)
        ok = ok and o["decision"] == e["expected_decision"] and o["reason_code"] == e["expected_reason"]
        if e["expected_decision"] == "ACCEPT":
            ok = ok and o["eligible_json"] == e["expected_object"] and o["canonical_hex"] == e["expected_canonical_hex"]
    return ok, len(rows)
r4ok, r4n = replay("R4_ADVERSARIAL_EXPECTED.jsonl")
r4aok, r4an = replay("R4A_CORRECTIVE_EXPECTED.jsonl")
chk("r4_replay_71", r4ok and r4n == 71)
chk("r4a_replay_21", r4aok and r4an == 21)

# boundary KAT exact 31 + unique
kat = [json.loads(l) for l in (BASE / "P02_BOUNDARY_KAT.R4.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
chk("boundary_31_unique", len(kat) == 31 and len({k["input_sha256"] for k in kat}) == 31)

# commitment: recompute roots from leaf_digests (independent split) and node preimages
def rec(xs):
    n = len(xs)
    if n == 0:
        return hashlib.sha256(b"\x02\x00").digest()
    if n == 1:
        return xs[0]
    k = 1
    while k * 2 < n:
        k *= 2
    return hashlib.sha256(b"\x01" + rec(xs[:k]) + rec(xs[k:])).digest()
ck = [json.loads(l) for l in (BASE / "COMMITMENT_V3_KAT.P03FINAL.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
EXPECT = {"empty": 0, "single": 1, "two": 2, "three": 3, "five": 5, "duplicate": 3,
          "ordered_distinct": 5, "permutation_same_multiset": 5, "changed_pid": 2, "changed_construction": 2}
byname = {c["case_id"]: c for c in ck}
chk("kat_all_cases_present", set(EXPECT) <= set(byname))
chk("kat_cardinalities_exact", all((byname[n]["actual_leaf_count"] == v == len(byname[n]["leaf_digests"])
                                    == len(byname[n]["leaf_preimages"])) for n, v in EXPECT.items() if n in byname))
chk("kat_leaf_from_preimage", all(hashlib.sha256(bytes.fromhex(p)).hexdigest() == d
                                  for c in ck for p, d in zip(c["leaf_preimages"], c["leaf_digests"])))
chk("kat_roots_recomputed", all(rec([bytes.fromhex(h) for h in c["leaf_digests"]]).hex() == c["recursive_root"] == c["stack_root"] for c in ck))
chk("kat_node_preimages", all(hashlib.sha256(bytes.fromhex(n["preimage"])).hexdigest() == n["digest"]
                              for c in ck for n in c["internal_nodes"]))
_o = byname["ordered_distinct"]["ordered_record_ids"]; _p = byname["permutation_same_multiset"]["ordered_record_ids"]
chk("kat_multiset_equal_sequence_differs", sorted(_o) == sorted(_p) and _o != _p)
_two = byname["two"]["recursive_root"]
chk("kat_one_factor_differs", byname["changed_pid"]["recursive_root"] != _two and byname["changed_construction"]["recursive_root"] != _two)
chk("kat_empty_root_preimage_spec", byname["empty"]["empty_root_preimage"] == "0200" and byname["empty"]["recursive_root"] == hashlib.sha256(bytes.fromhex("0200")).hexdigest())

# required docs + dependency locks
req = ["P03_EXECUTION_PLAN.FINAL.md", "P03_METRIC_DICTIONARY.FINAL.yaml", "P03_ISOLATION_RECORD.md",
       "P03_IMPLEMENTATION_ALLOWLIST.json", "P03_EVALUATOR_ALLOWLIST.json", "PYTHON_REQUIREMENTS_LOCK.txt",
       "GO_DEPENDENCY_LOCK.md", "UNICODE_RUNTIME_VERIFICATION.json"]
chk("required_docs_present", all((BASE / n).exists() for n in req))

F["_pid"] = pid
F["_cd"] = cd
F["_fail"] = [k for k, v in F.items() if v is False]
print(json.dumps(F, indent=2))
sys.exit(0 if not F["_fail"] else 1)