#!/usr/bin/env python3
"""Generate the SYNTHETIC schema-validation fixtures for P00.3 (Lead decision B).

These records are **not** production artifact data and must never be reported as such. They exist
only to exercise the two JSON Schemas end to end:

    docs/synthetic_samples_k12.json  — 80 K-12 core records (10 fields)
    docs/synthetic_samples_e9.json   — 20 E9 extended records (16 fields)

Every record is generated deterministically from the protocol root seed 42 (AGENTS.md R3) and is
built so that it *should* validate; the validation result is still produced by
``py/canon/schema_validator.py``, not assumed here.

Field commitments are real digests: ``h_payer = sha256(salt || payer_id)`` and
``h_amount = sha256(salt || minor_units)`` with a per-record 16-hex salt, so the fixtures exercise
the 64-hex pattern rather than hard-coding one constant.

Usage:
    .venv/Scripts/python scripts/gen_synthetic_samples.py
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import random
from datetime import datetime, timedelta, timezone

SEED = 42
K12_COUNT = 80
E9_COUNT = 20
OUT_DIR = pathlib.Path(__file__).resolve().parents[1] / "docs"

CHANNELS = ["bank_api", "ewallet_callback", "recon_file", "manual"]
STATUSES = ["COUNTERSIGNED", "PROVISIONAL", "DISPUTED"]
FACULTIES = ["FEE", "FEEE1", "FIT", "ECO", "LAW"]
UTILITIES = ["electricity", "water", "internet", "tuition"]
BENEFICIARIES = ["SSC-HN-001", "SSC-HN-002", "SSC-DN-003", "SSC-HCM-004"]


def commit(value: str, salt: str) -> str:
    """SHA-256(salt || value) as 64 lowercase hex characters."""
    return hashlib.sha256(f"{salt}{value}".encode("utf-8")).hexdigest()


def base_record(rng: random.Random, index: int, day_offset: int) -> dict:
    """The ten K-12 fields, deterministic for a given seed/index."""
    salt = f"{rng.getrandbits(64):016x}"
    payer_id = f"PAYER-{rng.randrange(100000, 999999)}"
    minor_units = rng.randrange(1000, 5_000_000)
    issued = datetime(2026, 5, 1, tzinfo=timezone.utc) + timedelta(
        days=day_offset, hours=rng.randrange(0, 24), minutes=rng.randrange(0, 60), seconds=rng.randrange(0, 60)
    )
    return {
        "idem_key": f"evt-2026-{index:06d}",
        "source_seq": index,
        "beneficiary_code": rng.choice(BENEFICIARIES),
        "obligation_ref": f"INV-2026-{1000 + index:05d}",
        "h_payer": commit(payer_id, salt),
        "h_amount": commit(str(minor_units), salt),
        "channel": rng.choice(CHANNELS),
        "timestamp": issued.strftime("%Y-%m-%dT%H:%M:%S.") + f"{issued.microsecond // 1000:03d}Z",
        "status": rng.choice(STATUSES),
        "ingestion_auth_tag": commit(f"{index}|{salt}", salt),
    }


def e9_record(rng: random.Random, base: dict) -> dict:
    """K-12 record plus the six secondary-domain fields."""
    record = dict(base)
    year = 2026
    semester = rng.choice([1, 2])
    month = rng.randrange(1, 13)
    record.update(
        {
            "semester": f"{year}-{semester}",
            "faculty_code": rng.choice(FACULTIES),
            "university_id": f"UNI-{rng.randrange(1, 9999):04d}",
            "meter_id": f"MTR{rng.randrange(0, 99999):05d}",
            "bill_period": f"{year}-{month:02d}",
            "utility_type": rng.choice(UTILITIES),
        }
    )
    return record


def main() -> int:
    rng = random.Random(SEED)

    k12 = [base_record(rng, index, day_offset=index % 28) for index in range(1, K12_COUNT + 1)]
    e9_bases = [
        base_record(rng, index, day_offset=(index * 3) % 28)
        for index in range(K12_COUNT + 1, K12_COUNT + E9_COUNT + 1)
    ]
    e9 = [e9_record(rng, base) for base in e9_bases]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payloads = [
        ("synthetic_samples_k12.json", "k12_core.json", K12_COUNT, k12),
        ("synthetic_samples_e9.json", "e9_extended.json", E9_COUNT, e9),
    ]
    for filename, schema_name, count, records in payloads:
        payload = {
            "_note": (
                "SYNTHETIC fixture generated for schema validation only (P00.3, Lead decision B); "
                "not from a production artifact repository."
            ),
            "_generator": "scripts/gen_synthetic_samples.py",
            "_seed": SEED,
            "_schema": schema_name,
            "_count": count,
            "records": records,
        }
        path = OUT_DIR / filename
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {filename}: {count} records ({schema_name}), seed={SEED}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
