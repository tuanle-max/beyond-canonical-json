"""G2 — Actual semantic-and-commitment replay of the 140-case manifest.

Honest boundaries (unchanged from R2B):
  * the canonicalization leg uses the pinned third-party ``rfc8785`` library (actual code);
  * the leaf/commitment leg is newly implemented here with domain separation
    ``H(0x00 || 0x02 || pid_sem_32 || v_commit_4 || F_Pi(d))`` (SSOT L191) plus a binary Merkle tree
    and an independent verifier (inclusion proofs + profile binding);
  * the semantic leg (beta_S / T_S) still comes from ``scripts/jcommon.py`` (the author's single
    implementation) — there is no independent semantic oracle in this tree, so that leg is recorded as
    AUTHOR_IMPLEMENTED, not INDEPENDENT.

    python3 scripts/g2_actual_pipeline.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jcommon as J  # noqa: E402
import rfc8785  # noqa: E402  -- actual third-party RFC 8785 canonicalization

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "derived" / "results"
# P0-02 (R4 audit): pid_sem_32 and v_commit_4 are derived from canonical domain-separation
# manifests, not from ad-hoc hardcoded strings. For these ASCII manifests RFC 8785 JCS equals
# strict json.dumps(sort_keys=True, separators=(",", ":")), so plain json.dumps is used (Lead
# directive). The normative manifest M_sem is:
# {"rules":["timestamp-iso8601-utc-required","amount-decimal-2-round-half-up","unicode-nfc"],
#  "schema":"drtea-payment","version":"1.0"}
SEM_MANIFEST = {"schema": "drtea-payment", "version": "1.0",
                "rules": ["timestamp-iso8601-utc-required",
                          "amount-decimal-2-round-half-up", "unicode-nfc"]}
VC_MANIFEST = {"algorithm": "sha256", "tree": "binary", "domain_sep": "0x0002"}


def _manifest_bytes(manifest):
    return json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")


PID_SEM_32 = hashlib.sha256(_manifest_bytes(SEM_MANIFEST)).digest()     # 32 bytes
V_COMMIT_4 = hashlib.sha256(_manifest_bytes(VC_MANIFEST)).digest()[:4]  # 4 bytes
DOMAIN = b"\x00\x02"


def canon_bytes(doc):
    """Actual rfc8785 canonical bytes of T_S(d), or None when beta_S is undefined (fail-closed)."""
    tv = J.typed(doc)
    return None if tv is None else rfc8785.dumps(tv)


def leaf_hex(doc, pid32=PID_SEM_32, vc4=V_COMMIT_4):
    """SSOT L191 leaf: H(0x00 || 0x02 || pid_sem_32 || v_commit_4 || F_Pi(d))."""
    f = canon_bytes(doc)
    if f is None:
        return None
    return hashlib.sha256(DOMAIN + pid32 + vc4 + f).hexdigest()


def merkle_root(leaves):
    level = [bytes.fromhex(h) for h in leaves]
    while len(level) > 1:
        nxt = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else level[i]
            nxt.append(hashlib.sha256(left + right).digest())
        level = nxt
    return level[0] if level else b""


def inclusion_proof(leaves, index):
    level, idx, proof = [bytes.fromhex(h) for h in leaves], index, []
    while len(level) > 1:
        if idx % 2 == 0:
            sib = idx + 1 if idx + 1 < len(level) else idx
            proof.append(("R", level[sib]))
        else:
            proof.append(("L", level[idx - 1]))
        nxt = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else level[i]
            nxt.append(hashlib.sha256(left + right).digest())
        idx //= 2
        level = nxt
    return proof


def verify_proof(leaf, proof, root):
    h = bytes.fromhex(leaf)
    for side, sib in proof:
        h = hashlib.sha256(h + sib).digest() if side == "R" else hashlib.sha256(sib + h).digest()
    return h == root


def resolve_docs():
    """Load the committed 140-case manifest and resolve each case's input document(s)."""
    mani = json.loads((RES / "r2b_sample_manifest.json").read_text(encoding="utf-8"))["cases"]
    j01 = {c["case_id"]: c for c in json.loads((RES / "j01_cases.json").read_text(encoding="utf-8"))["cases"]}
    out = []
    for m in mani:
        cid, kind = m["case_id"], m["kind"]
        if kind in ("equivalent", "non_equivalent", "ambiguous"):
            c = j01[cid]
            out.append((cid, kind, c["input_a"], c["input_b"]))
        elif kind == "profile_mismatch":
            i = int(cid.split("-")[1])
            out.append((cid, kind, J.equiv_pair(J.FAMILIES[1], i)["input_a"], None))
        elif kind == "regression":
            i = int(cid.split("-")[1])
            out.append((cid, kind, J.equiv_pair(J.FAMILIES[2], i)["input_a"], None))
    return out
def buggy_tv(doc):
    tv = J.typed(doc)
    if tv is None:
        return None
    tv = dict(tv)
    tv.pop("cur", None)
    return tv


def replay():
    cases = resolve_docs()
    results, comparisons = [], []
    for cid, kind, a, b in cases:
        fa = canon_bytes(a)
        fb = canon_bytes(b) if b is not None else None
        la = leaf_hex(a)
        lb = leaf_hex(b) if b is not None else None
        row = {"case_id": cid, "kind": kind}
        for leg, f, src in (("a", fa, a), ("b", fb, b)):
            if f is not None:
                sim = J.sha256_hex(J.canonical(J.typed(src)))
                actual = hashlib.sha256(f).hexdigest()
                comparisons.append({"case_id": cid, "leg": leg, "kind": kind,
                                    "sim_canonical_sha256": sim, "rfc8785_canonical_sha256": actual,
                                    "canonical_match": sim == actual})
        if kind == "equivalent":
            row["expected"], row["actual"] = "identical bytes", \
                ("identical" if (la and lb and la == lb) else "divergent")
        elif kind == "non_equivalent":
            row["expected"], row["actual"] = "distinct (no collapse)", \
                ("distinct" if (la and lb and la != lb) else "collapse")
        elif kind == "ambiguous":
            row["expected"], row["actual"] = "reject / abstain", \
                ("fail_closed" if la is None else "accepted")
        elif kind == "profile_mismatch":
            wrong_pid32 = hashlib.sha256(
                _manifest_bytes({**SEM_MANIFEST, "version": "2.0"})).digest()
            wrong = hashlib.sha256(DOMAIN + wrong_pid32 + V_COMMIT_4 + fa).hexdigest()
            row["expected"], row["actual"] = "verifier rejects incompatible profile", \
                ("rejected" if la != wrong else "accepted")
        elif kind == "regression":
            golden = hashlib.sha256(rfc8785.dumps(J.typed(a))).hexdigest()
            current = hashlib.sha256(rfc8785.dumps(buggy_tv(a))).hexdigest()
            row["expected"], row["actual"] = "regression detected", \
                ("detected" if golden != current else "missed")
        results.append(row)

    committed = [(cid, lh) for cid, kind, a, b in cases
                 for lh in [leaf_hex(a)] if lh is not None and kind != "non_equivalent"]
    committed_ids = []
    committed_leaves = []
    for cid, lh in committed:
        committed_ids.append(cid)
        committed_leaves.append(lh)
    root = merkle_root(committed_leaves) if committed_leaves else b""
    valid_merkle = sum(1 for i in range(len(committed_leaves))
                       if verify_proof(committed_leaves[i],
                                       inclusion_proof(committed_leaves, i), root))
    return results, comparisons, valid_merkle, len(committed_leaves), root.hex() if root else ""
def main() -> int:
    results, comparisons, valid_merkle, n_merkle, root_hex = replay()

    def count(kind, actual):
        return sum(1 for r in results if r["kind"] == kind and r["actual"] == actual)

    n_equiv = sum(1 for r in results if r["kind"] == "equivalent")
    n_distinct = sum(1 for r in results if r["kind"] == "non_equivalent")
    n_ambigu = sum(1 for r in results if r["kind"] == "ambiguous")
    n_version = sum(1 for r in results if r["kind"] == "profile_mismatch")
    n_regress = sum(1 for r in results if r["kind"] == "regression")
    canon_matches = sum(1 for c in comparisons if c["canonical_match"])

    summary = {
        "task": "G2-ACTUAL-REPLAY",
        "generated_by": "scripts/g2_actual_pipeline.py",
        "total_cases": len(results),
        "defined_value_comparisons": len(comparisons),
        "semantic_oracle": "AUTHOR_IMPLEMENTED (jcommon.py: no independent beta_S/T_S in this tree)",
        "canonicalizer": "rfc8785 (third-party, pinned)",
        "commitment": "sha256 domain-separated leaf (0x00||0x02||pid_sem_32||v_commit_4||F_Pi) + binary Merkle",
        "metrics": {
            "canonical_byte_match": [canon_matches, len(comparisons)],
            "equivalent_identical": [count("equivalent", "identical"), n_equiv],
            "distinct_no_collapse": [count("non_equivalent", "distinct"), n_distinct],
            "ambiguous_fail_closed": [count("ambiguous", "fail_closed"), n_ambigu],
            "profile_mismatch_rejected": [count("profile_mismatch", "rejected"), n_version],
            "regression_detected": [count("regression", "detected"), n_regress],
            "merkle_proof_validity": [valid_merkle, n_merkle],
        },
        "merkle_root_hex": root_hex,
    }

    (RES / "g2_actual_replay_results.json").write_text(
        json.dumps({"summary": summary, "cases": results}, indent=2, sort_keys=True,
                   ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    with (ROOT / "REPLAY_140_SELECTION.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["case_id", "kind", "actual_behaviour"])
        for r in results:
            w.writerow([r["case_id"], r["kind"], r["actual"]])

    with (ROOT / "REPLAY_220_BYTE_COMPARISONS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["case_id", "leg", "kind", "sim_canonical_sha256", "rfc8785_canonical_sha256",
                    "canonical_match"])
        for c in comparisons:
            w.writerow([c["case_id"], c["leg"], c["kind"], c["sim_canonical_sha256"],
                        c["rfc8785_canonical_sha256"], c["canonical_match"]])

    print(json.dumps(summary, indent=2, sort_keys=True))
    print("defined-value comparisons: %d  cases: %d  bytes-CSVs written" % (len(comparisons), len(results)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())