"""Bundle G2 actual pipeline — reproduces REPLAY_*.csv and exports the 70 Merkle proof traces."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jcommon as J  # noqa: E402
import rfc8785  # noqa: E402

B = pathlib.Path(__file__).resolve().parents[1]
FIX = B / "fixtures"
SEM_MANIFEST = {"schema": "drtea-payment", "version": "1.0",
                "rules": ["timestamp-iso8601-utc-required",
                          "amount-decimal-2-round-half-up", "unicode-nfc"]}
VC_MANIFEST = {"algorithm": "sha256", "tree": "binary", "domain_sep": "0x0002"}


def _mbytes(m):
    return json.dumps(m, sort_keys=True, separators=(",", ":")).encode("utf-8")


PID32 = hashlib.sha256(_mbytes(SEM_MANIFEST)).digest()
VC4 = hashlib.sha256(_mbytes(VC_MANIFEST)).digest()[:4]
DOM = b"\x00\x02"


def canon(d):
    tv = J.typed(d)
    return None if tv is None else rfc8785.dumps(tv)


def leaf_of(d):
    f = canon(d)
    return None if f is None else hashlib.sha256(DOM + PID32 + VC4 + f).digest()


def root(leaves):
    level = [bytes.fromhex(h) for h in leaves]
    while len(level) > 1:
        n = []
        for i in range(0, len(level), 2):
            l = level[i]; r = level[i + 1] if i + 1 < len(level) else level[i]
            n.append(hashlib.sha256(l + r).digest())
        level = n
    return level[0]


def proof_of(leaves, index):
    level = [bytes.fromhex(h) for h in leaves]
    idx, out = index, []
    while len(level) > 1:
        if idx % 2 == 0:
            sib = idx + 1 if idx + 1 < len(level) else idx
            out.append(["R", level[sib].hex()])
        else:
            out.append(["L", level[idx - 1].hex()])
        n = []
        for i in range(0, len(level), 2):
            l = level[i]; r = level[i + 1] if i + 1 < len(level) else level[i]
            n.append(hashlib.sha256(l + r).digest())
        idx //= 2
        level = n
    return out


def resolve():
    mani = json.loads((FIX / "r2b_sample_manifest.json").read_text(encoding="utf-8"))["cases"]
    j01 = {c["case_id"]: c for c in json.loads((FIX / "j01_cases.json").read_text(encoding="utf-8"))["cases"]}
    out = []
    for m in mani:
        cid, kind = m["case_id"], m["kind"]
        if kind in ("equivalent", "non_equivalent", "ambiguous"):
            c = j01[cid]; out.append([cid, kind, c["input_a"], c["input_b"]])
        elif kind == "profile_mismatch":
            i = int(cid.split("-")[1]); out.append([cid, kind, J.equiv_pair(J.FAMILIES[1], i)["input_a"], None])
        else:
            i = int(cid.split("-")[1]); out.append([cid, kind, J.equiv_pair(J.FAMILIES[2], i)["input_a"], None])
    return out


def main() -> int:
    wrong = hashlib.sha256(_mbytes({**SEM_MANIFEST, "version": "2.0"})).digest()
    cases = resolve()
    rows, cmps = [], []
    for cid, kind, a, b in cases:
        fa, fb = canon(a), canon(b) if b is not None else None
        la, lb = leaf_of(a), leaf_of(b) if b is not None else None
        for leg, f, s in (("a", fa, a), ("b", fb, b)):
            if f is not None:
                simv = J.sha256_hex(J.canonical(J.typed(s))); act = hashlib.sha256(f).hexdigest()
                cmps.append([cid, leg, kind, simv, act, str(simv == act)])
        if kind == "equivalent":
            beh = "identical" if (la and lb and la == lb) else "divergent"
        elif kind == "non_equivalent":
            beh = "distinct" if (la and lb and la != lb) else "collapse"
        elif kind == "ambiguous":
            beh = "fail_closed" if la is None else "accepted"
        elif kind == "profile_mismatch":
            beh = "rejected" if la.hex() != hashlib.sha256(DOM + wrong + VC4 + fa).hexdigest() else "accepted"
        else:
            gold = hashlib.sha256(rfc8785.dumps(J.typed(a))).hexdigest()
            tv = dict(J.typed(a)); tv.pop("cur", None)
            beh = "detected" if gold != hashlib.sha256(rfc8785.dumps(tv)).hexdigest() else "missed"
        rows.append([cid, kind, beh])

    committed = [(cid, leaf_of(a)) for cid, kind, a, b in cases
                 if leaf_of(a) is not None and kind != "non_equivalent"]
    leaves = [lh.hex() for _, lh in committed]
    rt = root(leaves)
    proofs = []
    for i, (cid, lh) in enumerate(committed):
        src = next(c[2] for c in cases if c[0] == cid)
        proofs.append({"case_id": cid, "canonical_bytes_hex": canon(src).hex(),
                       "pid_sem_hex": PID32.hex(), "v_commit_hex": VC4.hex(),
                       "leaf_hash": lh.hex(), "root_hash": rt.hex(),
                       "proof_path": proof_of(leaves, i), "expected_valid": True})

    with (B / "REPLAY_140_SELECTION.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["case_id", "kind", "actual_behaviour"]); w.writerows(rows)
    with (B / "REPLAY_220_BYTE_COMPARISONS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["case_id", "leg", "kind", "sim_canonical_sha256", "rfc8785_canonical_sha256",
                    "canonical_match"]); w.writerows(cmps)
    (B / "proofs").mkdir(exist_ok=True)
    (B / "proofs" / "merkle_proof_traces.json").write_text(
        json.dumps({"root_hash": rt.hex(), "proofs": proofs}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print("wrote REPLAY CSVs + merkle_proof_traces.json (%d traces)" % len(proofs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())