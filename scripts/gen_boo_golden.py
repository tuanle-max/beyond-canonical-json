"""Generate the P01.1 golden set: 100 pairs per the Lead-approved policy (2026-11-07).

Distribution (Lead policy, resolved against B1 = 50 Eq + 50 negative):

    Eq  semantic   30 = 10 status alias + 10 timestamp format + 10 obligation_ref absent
    Eq  identity   20
    Neq mandatory  20 = 9 mandatory fields x 2 (18) + 2 cross-field (M7)
    Abstain        15 = 9 metadata missing (3 keys x 3) + 3 E9 domain missing + 3 mandatory missing
    NC (§4)         5 = NC1..NC5
    Neq extended   10 = 5 E9 domain mismatch + 5 cross-field violations
    ---------------------------------------------------------------
    total         100 = 50 Eq + 50 negative

Rules honoured:
  * only normalisations with a §2 basis are used for Eq pairs (status alias map, timestamp
    representation, obligation_ref absent per M3) — no amount/unit arithmetic (CR-0007(6));
  * every expectation is derived from docs/business_rules.md v1.0 and the CR-0007 amendments,
    never from observed output: the Rust test is the oracle.
  * seed 42: the RNG only picks between pre-approved variants, so the distribution is fixed.

Usage:  .venv/Scripts/python.exe scripts/gen_boo_golden.py
Outputs: crates/boo/tests/golden_set.json, crates/boo/tests/golden_set_summary.md
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import random
from datetime import datetime, timezone

SEED = 42
RNG = random.Random(SEED)

REPO = pathlib.Path(__file__).resolve().parents[1]
TESTS = REPO / "crates" / "boo" / "tests"

# 2026-05-14T09:31:07Z — timestamp year 2026 ⇒ M7 window [2025, 2026]
TS0 = 1_778_751_067_000
TS_TOLERANCE_MS = 1_000


def h(label: str) -> str:
    """Deterministic 64-char lowercase hex commitment stand-in."""
    return hashlib.sha256(f"boo-golden-v1:{label}".encode()).hexdigest()


def rfc3339(epoch_ms: int) -> str:
    """Whole-second epoch ms → `YYYY-MM-DDTHH:MM:SSZ` (must be ms-aligned)."""
    assert epoch_ms % 1000 == 0, epoch_ms
    moment = datetime.fromtimestamp(epoch_ms // 1000, tz=timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def metadata(unit: str | None = "minor_units", tz: str | None = "UTC",
             schema_version: str | None = "1.0") -> dict:
    meta = {}
    if unit is not None:
        meta["unit"] = unit
    if tz is not None:
        meta["tz"] = tz
    if schema_version is not None:
        meta["schema_version"] = schema_version
    return meta


def core(i: int, *, obligation: str | None = "INV-2026-0007", timestamp: int = TS0,
         status: str = "COUNTERSIGNED", channel: str = "bank_api",
         meta: dict | None = None) -> dict:
    """A complete K-12 core record (all nine mandatory fields present)."""
    return {
        "idem_key": f"evt-2026-{i:04d}",
        "source_seq": i + 1,
        "beneficiary_code": f"SSC-HN-{i % 50 + 1:03d}",
        "obligation_ref": obligation,
        "h_payer": h(f"payer-{i}"),
        "h_amount": h(f"amount-{i}"),
        "channel": channel,
        "timestamp": timestamp,
        "status": status,
        "ingestion_auth_tag": h(f"auth-{i}"),
        "metadata": metadata() if meta is None else meta,
    }


E9_DEFAULTS = {
    "semester": "2026-1",
    "faculty_code": "FEE",
    "university_id": "UNI-0007",
    "meter_id": "MTR00A17",
    "bill_period": "2026-05",
    "utility_type": "electricity",
}


def e9(record: dict, **overrides) -> dict:
    """K-12 record + the six E9 domain fields (all present by default)."""
    extended = dict(record)
    extended.update(E9_DEFAULTS)
    extended.update(overrides)
    return extended


PAIRS: list[dict] = []


def add(category: str, pair_id: str, schema: str, expected: str, reason: str,
        a: dict, b: dict, labels: list[str]) -> None:
    PAIRS.append(
        {
            "id": pair_id,
            "category": category,
            "schema": schema,
            "expected": expected,
            "reason": reason,
            "labels": labels,
            "a": a,
            "b": b,
        }
    )


def field_reason(field: str) -> str:
    return f"FIELD_MISMATCH: {field}"


def abstain_reason(missing: str) -> str:
    return f"INSUFFICIENT_METADATA: {missing}"


CROSS_FIELD_REASON = "CROSS_FIELD_VIOLATION: M7+bill_period"

# ---------------------------------------------------------------------------------------------
# 1. Eq semantic — 30 (10 + 10 + 10)
# ---------------------------------------------------------------------------------------------

# CR-0007(1) ratified alias table (Lead, 2026-11-07). P01.1b requires the Eq pairs to draw from
# the whole table uniformly, one alias per pair, each paired with its own canonical group.
RATIFIED_ALIASES = [
    ("countersigned", "COUNTERSIGNED"),
    ("paid", "COUNTERSIGNED"),
    ("settled", "COUNTERSIGNED"),
    ("completed", "COUNTERSIGNED"),
    ("provisional", "PROVISIONAL"),
    ("pending", "PROVISIONAL"),
    ("awaiting", "PROVISIONAL"),
    ("disputed", "DISPUTED"),
    ("rejected", "DISPUTED"),
    ("failed", "DISPUTED"),
]
assert len(RATIFIED_ALIASES) == 10, "the ratified table has ten aliases"

for n, (alias, canonical) in enumerate(RATIFIED_ALIASES):
    i = n
    add("eq_status_alias", f"EQ-STATUS-{n + 1:02d}", "k12", "Eq", "",
        core(i, status=canonical), core(i, status=alias),
        ["§2 status alias map — ratified table CR-0007(1)", f"{alias} -> {canonical}"])

for n in range(10):
    i = 20 + n
    ts = TS0 + n * 1000  # whole seconds: the same instant on both sides
    add("eq_timestamp_format", f"EQ-TS-{n + 1:02d}", "k12", "Eq", "",
        core(i, timestamp=ts), core(i, timestamp=rfc3339(ts)),
        ["§2 timestamp (epoch ms vs RFC 3339 Z)", f"instant {rfc3339(ts)}"])

for n in range(10):
    i = 40 + n
    add("eq_optional_absent", f"EQ-OPT-{n + 1:02d}", "k12", "Eq", "",
        core(i, obligation=None), core(i, obligation=None),
        ["§6 optional field + M3: obligation_ref absent on both sides"])

# ---------------------------------------------------------------------------------------------
# 2. Eq identity — 20 (10 k12 + 10 e9): reflexivity a == a
# ---------------------------------------------------------------------------------------------

for n in range(10):
    i = 60 + n
    record = core(i)
    add("eq_identity_k12", f"EQ-ID-K12-{n + 1:02d}", "k12", "Eq", "",
        record, json.loads(json.dumps(record)), ["§6 reflexivity (k12)"])

for n in range(10):
    i = 70 + n
    record = e9(core(i))
    add("eq_identity_e9", f"EQ-ID-E9-{n + 1:02d}", "e9", "Eq", "",
        record, json.loads(json.dumps(record)),
        ["§6 reflexivity (e9, all six domain fields present)"])

# ---------------------------------------------------------------------------------------------
# 3. Neq mandatory — 20 (9 fields x 2 = 18, plus 2 cross-field)
# ---------------------------------------------------------------------------------------------

MANDATORY_FIELDS = [
    "idem_key",
    "source_seq",
    "beneficiary_code",
    "h_payer",
    "h_amount",
    "channel",
    "timestamp",
    "status",
    "ingestion_auth_tag",
]

CHANNELS = ["bank_api", "ewallet_callback", "recon_file", "manual"]


def mutate_mandatory(record: dict, field: str, k: int) -> dict:
    """Copy of `record` with exactly one mandatory field changed canonically."""
    changed = dict(record)
    if field == "idem_key":
        changed["idem_key"] = f"evt-2026-9{k}9"
    elif field == "source_seq":
        changed["source_seq"] = record["source_seq"] + 100 + k
    elif field == "beneficiary_code":
        changed["beneficiary_code"] = f"SSC-HN-9{9 - k}9"
    elif field == "h_payer":
        changed["h_payer"] = h(f"payer-mut-{record['idem_key']}-{k}")
    elif field == "h_amount":
        changed["h_amount"] = h(f"amount-mut-{record['idem_key']}-{k}")
    elif field == "channel":
        alternatives = [c for c in CHANNELS if c != record["channel"]]
        changed["channel"] = alternatives[k % len(alternatives)]
    elif field == "timestamp":
        # well beyond the 1000 ms tolerance of CR-0007(4), in both directions
        changed["timestamp"] = record["timestamp"] + (5_000 if k == 0 else -5_000)
    elif field == "status":
        changed["status"] = "DISPUTED" if k == 0 else "PROVISIONAL"
    elif field == "ingestion_auth_tag":
        changed["ingestion_auth_tag"] = h(f"auth-mut-{record['idem_key']}-{k}")
    else:  # pragma: no cover
        raise AssertionError(field)
    return changed


for index, field in enumerate(MANDATORY_FIELDS):
    for k in range(2):
        i = 90 + index * 2 + k
        base = core(i)
        add("neq_mandatory", f"NEQ-MAND-{field.upper()}-{k + 1:02d}", "k12", "Neq",
            field_reason(field), base, mutate_mandatory(base, field, k),
            [f"§6 mandatory field {field} differs canonically"])

# 2 cross-field pairs (M7): identical records, bill_period outside [year-1, year] on both sides.
for k, period in enumerate(["2024-05", "2023-11"]):
    i = 120 + k
    record = e9(core(i), bill_period=period)
    add("neq_cross_field", f"NEQ-XF-{k + 1:02d}", "e9", "Neq", CROSS_FIELD_REASON,
        record, json.loads(json.dumps(record)),
        ["§3 M7: bill_period year outside [timestamp.year-1, timestamp.year]",
         f"bill_period {period}"])


# ---------------------------------------------------------------------------------------------
# 4. Abstain — 15 (9 metadata + 3 E9 domain + 3 mandatory)
# ---------------------------------------------------------------------------------------------

for n, key in enumerate(["unit", "tz", "schema_version"]):
    for k in range(3):
        i = 130 + n * 3 + k
        base = core(i)
        broken = json.loads(json.dumps(base))
        del broken["metadata"][key]
        add("abstain_metadata", f"ABS-META-{key.upper()}-{k + 1:02d}", "k12", "Abstain",
            abstain_reason(key), base, broken,
            ["§5/§3 M8: business metadata missing ⇒ INSUFFICIENT_METADATA", f"removed {key}"])

for n, field in enumerate(["semester", "university_id", "meter_id"]):
    i = 140 + n
    base = e9(core(i))
    broken = json.loads(json.dumps(base))
    del broken[field]
    add("abstain_e9_domain", f"ABS-E9-{field.upper()}-01", "e9", "Abstain",
        abstain_reason(field), base, broken,
        ["§2: E9 domain field missing ⇒ ABSTAIN", f"removed {field}"])

for n, field in enumerate(["idem_key", "channel", "status"]):
    i = 150 + n
    base = core(i)
    broken = json.loads(json.dumps(base))
    del broken[field]
    add("abstain_mandatory", f"ABS-MAND-{field.upper()}-01", "k12", "Abstain",
        abstain_reason(field), base, broken,
        ["§2: mandatory field missing ⇒ ABSTAIN (CR-0007(5))", f"removed {field}"])

# ---------------------------------------------------------------------------------------------
# 5. Negative controls — 5 (business_rules.md §4)
# ---------------------------------------------------------------------------------------------

NC_BASE = core(160)
NC_CASES = [
    ("NC1", "h_amount", h("nc1-amount"), "NC1 (§4): amount differs"),
    ("NC2", "h_payer", h("nc2-payer"), "NC2 (§4): payer commitment input differs"),
    ("NC3", "beneficiary_code", "SSC-HN-777", "NC3 (§4): beneficiary_code differs"),
    ("NC4", "status", "DISPUTED", "NC4 (§4): status differs"),
    ("NC5", "timestamp", 5_000, "NC5 (§4): timestamp differs by more than one second"),
]

for label, field, value, description in NC_CASES:
    mutated = json.loads(json.dumps(NC_BASE))
    if field == "timestamp":
        mutated["timestamp"] = NC_BASE["timestamp"] + value
    else:
        mutated[field] = value
    add("negative_control", f"{label}-01", "k12", "Neq", field_reason(field),
        json.loads(json.dumps(NC_BASE)), mutated, [description])

# ---------------------------------------------------------------------------------------------
# 6. Neq extended — 10 (5 E9 domain mismatch + 5 cross-field violations)
# ---------------------------------------------------------------------------------------------

E9_FIELD_CASES = [
    ("semester", "2026-2"),
    ("faculty_code", "FBA"),
    ("university_id", "UNI-0012"),
    ("meter_id", "MTR00B21"),
    ("utility_type", "water"),
]

for n, (field, value) in enumerate(E9_FIELD_CASES):
    i = 170 + n
    a = e9(core(i))
    b = json.loads(json.dumps(a))
    b[field] = value
    add("neq_e9_field", f"NEQ-E9-FIELD-{field.upper()}-01", "e9", "Neq", field_reason(field),
        a, b, ["§2/§6 E9 domain field differs canonically",
               "bill_period kept inside the M7 window so only the field mismatch can fire",
               f"{field} -> {value}"])

for n, period in enumerate(["2020-01", "2021-07", "2022-11", "2023-03", "2024-12"]):
    i = 180 + n
    a = e9(core(i), bill_period=period)
    add("neq_e9_cross_field", f"NEQ-E9-XF-{n + 1:02d}", "e9", "Neq", CROSS_FIELD_REASON,
        a, json.loads(json.dumps(a)),
        ["§3 M7 violated on both sides ⇒ cross-field Neq (§6)",
         f"bill_period {period} outside [2025, 2026]"])


# ---------------------------------------------------------------------------------------------
# Self-checks + emission
# ---------------------------------------------------------------------------------------------

CATEGORY_ORDER = [
    ("eq_status_alias", "Eq semantic — status alias map (§2, CR-0007(1))", "Eq"),
    ("eq_timestamp_format", "Eq semantic — timestamp epoch ms vs RFC 3339 (§2)", "Eq"),
    ("eq_optional_absent", "Eq semantic — obligation_ref absent on both sides (M3, §6)", "Eq"),
    ("eq_identity_k12", "Eq identity — reflexivity, schema k12", "Eq"),
    ("eq_identity_e9", "Eq identity — reflexivity, schema e9", "Eq"),
    ("neq_mandatory", "Neq — one mandatory field differs (§6)", "Neq"),
    ("neq_cross_field", "Neq — cross-field M7 violation (§3)", "Neq"),
    ("abstain_metadata", "Abstain — business metadata missing (§5)", "Abstain"),
    ("abstain_e9_domain", "Abstain — E9 domain field missing (§2)", "Abstain"),
    ("abstain_mandatory", "Abstain — mandatory field missing (§2)", "Abstain"),
    ("negative_control", "Neq — §4 negative controls NC1–NC5", "Neq"),
    ("neq_e9_field", "Neq — E9 domain field differs (§2/§6)", "Neq"),
    ("neq_e9_cross_field", "Neq — cross-field M7 violation, e9 (§3)", "Neq"),
]

EXPECTED_TOTALS = {
    "eq_status_alias": 10,
    "eq_timestamp_format": 10,
    "eq_optional_absent": 10,
    "eq_identity_k12": 10,
    "eq_identity_e9": 10,
    "neq_mandatory": 18,
    "neq_cross_field": 2,
    "abstain_metadata": 9,
    "abstain_e9_domain": 3,
    "abstain_mandatory": 3,
    "negative_control": 5,
    "neq_e9_field": 5,
    "neq_e9_cross_field": 5,
}


def counts() -> dict[str, int]:
    result = {category: 0 for category in EXPECTED_TOTALS}
    for pair in PAIRS:
        result[pair["category"]] += 1
    return result


def self_check() -> None:
    actual = counts()
    assert actual == EXPECTED_TOTALS, (actual, EXPECTED_TOTALS)
    assert len(PAIRS) == 100, len(PAIRS)

    ids = [pair["id"] for pair in PAIRS]
    assert len(ids) == len(set(ids)), "duplicate pair ids"

    eq = sum(1 for pair in PAIRS if pair["expected"] == "Eq")
    negative = sum(1 for pair in PAIRS if pair["expected"] != "Eq")
    assert (eq, negative) == (50, 50), (eq, negative)

    for pair in PAIRS:
        assert pair["schema"] in {"k12", "e9"}
        assert pair["expected"] in {"Eq", "Neq", "Abstain"}
        for side in ("a", "b"):
            record = pair[side]
            assert isinstance(record, dict), pair["id"]
            for field in ("h_payer", "h_amount", "ingestion_auth_tag"):
                value = record.get(field)
                if value is not None:
                    assert len(value) == 64 and all(c in "0123456789abcdef" for c in value), (
                        pair["id"], side, field,
                    )
            if pair["schema"] == "e9":
                assert "semester" in pair["a"] or "semester" in pair["b"], pair["id"]


def write_golden_set() -> pathlib.Path:
    document = {
        "version": "1.0.0",
        "status": "final",
        "owner": "Lead policy 2026-11-07; generated by scripts/gen_boo_golden.py",
        "rules_version": "docs/business_rules.md v1.0 + CR-0007 amendments (2026-11-07)",
        "seed": SEED,
        "distribution": {"eq": 50, "negative": 50, "total": 100},
        "pairs": PAIRS,
    }
    path = TESTS / "golden_set.json"
    path.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    return path


def write_summary() -> pathlib.Path:
    actual = counts()
    lines: list[str] = []
    lines.append("# P01.1 golden set — distribution and samples\n")
    lines.append(
        "Generated by `scripts/gen_boo_golden.py` (seed 42) from the Lead-approved policy\n"
        "(2026-11-07). Rule basis: `docs/business_rules.md` v1.0 + CR-0007 amendments.\n"
    )
    lines.append(f"* `tests/golden_set.json` — {len(PAIRS)} pairs, `status: final`, seed {SEED}")
    lines.append("* split: **50 Eq + 50 negative**")
    lines.append("")
    lines.append("## Distribution\n")
    lines.append("| category | expectation | count | rule basis |")
    lines.append("|---|---|---:|---|")
    for category, description, expectation in CATEGORY_ORDER:
        lines.append(f"| `{category}` | {expectation} | {actual[category]} | {description} |")
    lines.append(f"| **total** |  | **{len(PAIRS)}** | 50 Eq / 50 negative |")
    lines.append("")

    wanted = [
        "EQ-STATUS-01",
        "EQ-TS-01",
        "NEQ-MAND-H_AMOUNT-01",
        "NEQ-MAND-TIMESTAMP-01",
        "ABS-META-UNIT-01",
        "ABS-MAND-STATUS-01",
        "NC1-01",
        "NC3-01",
        "NEQ-E9-FIELD-SEMESTER-01",
        "NEQ-E9-XF-01",
    ]
    by_id = {pair["id"]: pair for pair in PAIRS}
    lines.append("## 10 sample pairs\n")
    for sample_id in wanted:
        pair = by_id[sample_id]
        suffix = f" / `{pair['reason']}`" if pair["reason"] else ""
        lines.append(f"### `{pair['id']}` → expected **{pair['expected']}**{suffix}\n")
        lines.append(f"* category: `{pair['category']}` · schema: `{pair['schema']}`")
        lines.append(f"* labels: {'; '.join(pair['labels'])}\n")
        lines.append("```json")
        lines.append(json.dumps({"a": pair["a"], "b": pair["b"]}, indent=2, ensure_ascii=False))
        lines.append("```\n")

    path = TESTS / "golden_set_summary.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return path


def main() -> None:
    self_check()
    golden = write_golden_set()
    summary = write_summary()
    actual = counts()
    eq = sum(1 for pair in PAIRS if pair["expected"] == "Eq")
    print(f"golden set: {len(PAIRS)} pairs (Eq={eq}, negative={len(PAIRS) - eq}) seed={SEED}")
    for category, _, expectation in CATEGORY_ORDER:
        print(f"  {category:<22} {expectation:<8} {actual[category]}")
    print(f"wrote {golden.relative_to(REPO)}")
    print(f"wrote {summary.relative_to(REPO)}")


if __name__ == "__main__":
    main()

