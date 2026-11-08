"""R2B — 140-case replay: sample selection + the only ACTUAL code cross-check available (RFC 8785 JCS).

Task 2 of R2B asks to run the cases through the *actual* Rust BOO / JS adapter / canonlint CLI / Merkle
verifier. That stack does NOT exist for the SSOT business model in this repository:

  * crates/boo::equivalent operates on the K-12/E9 payment Record (S1/S2), not on the SSOT beta_S/T_S
    typed profile (Timestamp/Amount/Unicode/Null/Schema-Aliases over payment + credential records);
  * scripts/canonlint.py is a six-check CI pin/vector guard, not a semantic oracle;
  * py/canon/pipeline.merkle_root is a domain-separated (0x01) odd-promotion tree for the LNNS pipeline,
    not the J04 plain sha256(left||right) tree;
  * there is no JavaScript adapter for the SSOT model in this tree.

Consequently this script does what IS honest: (a) selects the 140-case manifest; (b) cross-checks the
simulator's canonical form against the pinned third-party RFC 8785 implementation (rfc8785.dumps) on
every defined typed value. The business-oracle / Merkle / JS legs are recorded as NOT_AVAILABLE, not
simulated-and-labelled-as-actual.

    python3 scripts/gen_r2b_replay.py
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jcommon as J  # noqa: E402
import rfc8785  # noqa: E402  -- the one actual third-party implementation

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "derived" / "results"
GEN = "scripts/gen_r2b_replay.py"


def load(name):
    return json.loads((RES / name).read_text(encoding="utf-8"))


def _typed_json(doc):
    tv = J.typed(doc)
    return None if tv is None else tv


def main() -> int:
    cases = load("j01_cases.json")["cases"]
    by_fam_kind = {}
    for c in cases:
        by_fam_kind.setdefault((c["family"], c["kind"]), []).append(c)

    sample = []
    # 50 equivalent pairs: prioritise numeric boundaries (Amount), timestamp edges, Unicode NFC/NFD
    for fam, n in (("Amount/Units", 18), ("Timestamp/Precision", 18), ("Unicode/IDs", 14)):
        sample += by_fam_kind.get((fam, "equivalent"), [])[:n]
    # 50 non-equivalent pairs (same families)
    for fam, n in (("Amount/Units", 18), ("Timestamp/Precision", 18), ("Unicode/IDs", 14)):
        sample += by_fam_kind.get((fam, "non_equivalent"), [])[:n]
    # 20 ambiguous
    sample += by_fam_kind.get(("Ambiguous", "ambiguous"), [])[:20]
    # 10 profile mismatch + 10 regression: re-derived from the deterministic generator (j02/j03 store
    # only aggregate counts, not case records)
    mismatch = [J.equiv_pair(J.FAMILIES[1], i)["input_a"] for i in range(10)]
    regression = [J.equiv_pair(J.FAMILIES[2], i)["input_a"] for i in range(10)]

    manifest = []
    replay = {
        "task": "R2B",
        "generated_by": GEN,
        "total_cases": 140,
        "replay_status": "PARTIAL — Rust BOO / JS adapter / Merkle verifier NOT_AVAILABLE for this model; "
                         "JCS layer cross-checked against the pinned rfc8785 library",
        "cases": [],
    }
    jcs_match = 0
    jcs_checked = 0

    def emit(cid, kind, doc_a, doc_b):
        nonlocal jcs_match, jcs_checked
        fa = _typed_json(doc_a)
        fb = _typed_json(doc_b) if doc_b is not None else None
        a_ok = b_ok = None
        if fa is not None:
            jcs_checked += 1
            a_ok = (J.canonical(fa) == rfc8785.dumps(fa))  # simulator canonical vs actual RFC 8785
        if fb is not None:
            jcs_checked += 1
            b_ok = (J.canonical(fb) == rfc8785.dumps(fb))
        if a_ok and (b_ok is not None):  # both defined legs agree with rfc8785
            pass
        if a_ok:
            jcs_match += 1
        if b_ok:
            jcs_match += 1
        return {
            "case_id": cid, "kind": kind,
            "jcs_sim_matches_rfc8785_a": a_ok,
            "jcs_sim_matches_rfc8785_b": b_ok,
            "rust_boo": "NOT_AVAILABLE", "js_adapter": "NOT_AVAILABLE", "merkle_verifier": "NOT_AVAILABLE",
        }

    for c in sample:
        rec = emit(c["case_id"], c["kind"], c["input_a"], c["input_b"])
        manifest.append({"case_id": c["case_id"], "kind": c["kind"], "family": c["family"],
                         "source": "j01_cases.json"})
        replay["cases"].append(rec)
    for i, d in enumerate(mismatch):
        cid = "PM-%02d" % i
        rec = emit(cid, "profile_mismatch", d, None)
        manifest.append({"case_id": cid, "kind": "profile_mismatch", "family": J.FAMILIES[1],
                         "source": "re-derived (j02/j03 store counts only)"})
        replay["cases"].append(rec)
    for i, d in enumerate(regression):
        cid = "RG-%02d" % i
        rec = emit(cid, "regression", d, None)
        manifest.append({"case_id": cid, "kind": "regression", "family": J.FAMILIES[2],
                         "source": "re-derived (j02 store counts only)"})
        replay["cases"].append(rec)

    replay["jcs_layer"] = {"sim_rfc8785_matches": jcs_match, "defined_values_checked": jcs_checked}

    RES.mkdir(parents=True, exist_ok=True)
    (RES / "r2b_sample_manifest.json").write_text(
        json.dumps({"task": "R2B", "generated_by": GEN, "total_cases": len(manifest),
                    "cases": manifest}, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n")
    (RES / "r2b_replay_results.json").write_text(
        json.dumps(replay, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n")
    print("manifest cases:", len(manifest))
    print("replay cases:", len(replay["cases"]))
    print("JCS layer: %d/%d defined values match the real RFC 8785 implementation"
          % (jcs_match, jcs_checked))
    print("full-stack status:", replay["replay_status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())