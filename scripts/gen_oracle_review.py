"""G2 - Oracle manual-review sample (50 stratified cases) with an INDEPENDENT re-derivation.

Selects 10 cases per bucket, re-derives the expected label with a *separate* implementation
(Decimal / datetime / direct field comparison - it does NOT call scripts/jcommon.py), and writes
docs/ORACLE_MANUAL_REVIEW.csv.

NOTE: `manual_adjudication` is filled by the AGENT as a triage re-check (the `reviewer` column says so).
`human_signoff` is left blank because the manuscript promises *independent human* adjudication and this
agent authored the oracle; a human must still sign.

    python3 scripts/gen_oracle_review.py
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import pathlib
import unicodedata
from decimal import Decimal

ROOT = pathlib.Path(__file__).resolve().parents[1]
CASES = ROOT / "derived" / "results" / "j01_cases.json"
OUT = ROOT / "docs" / "ORACLE_MANUAL_REVIEW.csv"

BUCKET = {"Ambiguous": "ambiguous", "Unicode/IDs": "unicode_boundary", "Amount/Units": "numeric_edge",
          "Timestamp/Precision": "timestamp_edge", "Schema Aliases": "schema_alias"}


def indep_beta(doc):
    """Independent business-key derivation (separate code path from jcommon.beta)."""
    eid = doc.get("event_id")
    ts = doc.get("timestamp")
    if isinstance(ts, bool) or ts is None:
        return None
    if isinstance(ts, int):
        ms = ts
    else:
        s = str(ts).strip()
        if s.lstrip("-").isdigit():
            ms = int(s)
        else:
            val = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
            if val.tzinfo is None:
                val = val.replace(tzinfo=dt.timezone.utc)
            ms = int(val.timestamp() * 1000)
    cur = doc.get("currency")
    if cur is None:
        cur = doc.get("cur")
    scale = doc.get("scale")
    if cur is None or scale is None:
        return None
    amt = doc.get("amount")
    if amt is None:
        return None
    minor = int(Decimal(str(amt)) * (Decimal(10) ** int(scale)))
    bc = doc.get("beneficiary_code")
    if bc is None:
        bc = doc.get("beneficiary")
    bcn = unicodedata.normalize("NFKC", bc).strip() if bc is not None else None
    return (eid, ms, minor, cur.upper(), bcn, doc.get("obligation_ref"))


def rationale(family, kind, a):
    if family == "Ambiguous":
        missing = [k for k in ("currency", "scale") if k not in a]
        return "missing %s -> outside D_Pi*, must fail closed" % "/".join(missing)
    table = {
        ("Timestamp/Precision", "equivalent"): "same instant, 'Z' vs an explicit +07:00 offset",
        ("Timestamp/Precision", "non_equivalent"): "instants differ by one hour",
        ("Amount/Units", "equivalent"): "same minor units, decimal string vs JSON number",
        ("Amount/Units", "non_equivalent"): "major-unit amounts differ",
        ("Unicode/IDs", "equivalent"): "same identifier in NFC vs NFD (NFKC-equal)",
        ("Unicode/IDs", "non_equivalent"): "identifier differs beyond normalisation (accent vs none)",
        ("Schema Aliases", "equivalent"): "'currency' vs 'cur' alias holding the same value",
        ("Schema Aliases", "non_equivalent"): "currency value differs (USD vs EUR)",
    }
    return table.get((family, kind), "")


def select(cases):
    seen = {k: {"equivalent": [], "non_equivalent": [], "ambiguous": []} for k in BUCKET.values()}
    for c in cases:
        bucket = BUCKET.get(c["family"])
        if bucket:
            seen[bucket][c["kind"]].append(c)
    chosen = []
    for bucket in ("ambiguous", "unicode_boundary", "numeric_edge", "timestamp_edge", "schema_alias"):
        if bucket == "ambiguous":
            chosen += seen[bucket]["ambiguous"][:10]
        else:
            chosen += seen[bucket]["equivalent"][:5] + seen[bucket]["non_equivalent"][:5]
    return chosen


def main() -> int:
    cases = json.loads(CASES.read_text(encoding="utf-8"))["cases"]
    sample = select(cases)
    rows, agree, disagree = [], 0, []
    for c in sample:
        a, b = c["input_a"], c["input_b"]
        ba = indep_beta(a) if a is not None else None
        bb = indep_beta(b) if b is not None else None
        oracle = c["kind"]
        if oracle == "equivalent":
            indep = "equivalent" if (ba is not None and bb is not None and ba == bb) else "non_equivalent"
        elif oracle == "non_equivalent":
            indep = "non_equivalent" if (ba is not None and bb is not None and ba != bb) else "equivalent"
        else:
            indep = "ambiguous" if (ba is None and bb is None) else "defined"
        ok = (indep == oracle)
        if ok:
            agree += 1
        else:
            disagree.append((c["case_id"], oracle, indep))
        rows.append({
            "case_id": c["case_id"], "bucket": BUCKET[c["family"]], "family": c["family"],
            "oracle_label": oracle,
            "oracle_rationale": rationale(c["family"], oracle, a),
            "input_a_json": json.dumps(a, ensure_ascii=False, sort_keys=True),
            "input_b_json": json.dumps(b, ensure_ascii=False, sort_keys=True),
            "manual_adjudication": "AGREE" if ok else "DISAGREE",
            "adjudication_reason": ("independent re-derivation reproduces the oracle label" if ok
                                    else "independent re-derivation gives %s" % indep),
            "reviewer": "AGENT_EXPERIMENT_QA_LEAD",
            "human_signoff": "",
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fields = ["case_id", "bucket", "family", "oracle_label", "oracle_rationale", "input_a_json",
              "input_b_json", "manual_adjudication", "adjudication_reason", "reviewer", "human_signoff"]
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print("wrote docs/ORACLE_MANUAL_REVIEW.csv  cases=%d  AGREE=%d  DISAGREE=%d"
          % (len(rows), agree, len(disagree)))
    for cid, o, i in disagree:
        print("  DISAGREE", cid, "oracle=", o, "indep=", i)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())