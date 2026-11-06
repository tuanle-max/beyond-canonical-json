"""Canonicalisation mutators M1–M10 and their applicability matrices — P01.2 §2.

Each mutator takes a **raw event** (before commitment), returns ``(doc_a, doc_b, meta)``, and never
touches a commitment: the commitments are produced afterwards by ``transform.E_S``, so a mutation of
a business value automatically changes the digest (P01.2 §2.1).

Definitions follow ``docs/SCHEMA_TRACE.md`` (M-table) and the manuscript table:

=====  ======================  ==========================================  ============
id     name                    canonicalisation under test                  matrices
=====  ======================  ==========================================  ============
M1     timezone                offset (``+07:00``) vs ``Z`` instant         A (k12+e9)
M3     null vs absent          ``null`` vs missing ``obligation_ref``       A
M4     numeric typing          ``"1500"`` vs ``1500`` (amount pre-image)     A
M5     decimal scale           ``"1500.00"`` vs ``"1500.0"``                A
M6     enum case               ``paid`` vs ``PAID``                         A
M7     date format             ISO ``Z`` vs declared ``DD/MM/YYYY HH:mm``   A
M8     unit scaling            ``vnd`` vs ``thousand_vnd`` (+ metadata)     A
M2     Unicode NFC/NFD         NFC vs NFD text                              B (e9)
M9     whitespace              ``"electricity"`` vs ``"  electricity "``    B
M10    compound split          ``"2026-05"`` vs ``{year, month}``           B
=====  ======================  ==========================================  ============

``meta`` carries ``class``, ``target``, ``intended_eq`` plus the explicit ``intended_verdict`` and
``expected_stage`` (``accepted`` / ``invalid`` / ``reject``) so the funnel can attribute every pair.

Field-target deviations from ``SCHEMA_TRACE.md`` are recorded for the Lead in
``TASK_REPORT_P01_2.md`` (M2 cannot target ``faculty_code``/``utility_type`` because the ratified
schema constrains them to ``^[A-Z0-9]{3,6}$`` / a closed enum; M2 uses the free-text
``beneficiary_code`` instead, still only on e9 bases as Matrix B requires).
"""

from __future__ import annotations

import copy
import hashlib
import random
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping

from canon.transform import (
    CHANNELS,
    UTILITY_TYPES,
    nfc,
    parse_timestamp,
    render_timestamp,
)

#: Matrix A — applied to K-12 and E9 bases.
MATRIX_A: tuple[str, ...] = ("M1", "M3", "M4", "M5", "M6", "M7", "M8")
#: Matrix B — applied to E9 bases only.
MATRIX_B: tuple[str, ...] = ("M2", "M9", "M10")

MUTATOR_INFO: dict[str, dict[str, str]] = {
    "M1": {"name": "timezone", "target": "timestamp"},
    "M2": {"name": "Unicode NFC/NFD", "target": "beneficiary_code"},
    "M3": {"name": "null vs absent", "target": "obligation_ref"},
    "M4": {"name": "numeric typing", "target": "amount"},
    "M5": {"name": "decimal scale", "target": "amount"},
    "M6": {"name": "enum case", "target": "status"},
    "M7": {"name": "date format", "target": "timestamp"},
    "M8": {"name": "unit scaling", "target": "amount+metadata"},
    "M9": {"name": "whitespace", "target": "utility_type"},
    "M10": {"name": "compound split", "target": "bill_period"},
}

VND_PERIOD_START = datetime(2026, 5, 14, 9, 31, 7, tzinfo=timezone.utc)


def applicable_mutators(schema: str) -> tuple[str, ...]:
    """Matrix A for every base; Matrix B is E9-only (P01.2 §2.2)."""
    if schema not in {"k12", "e9"}:
        raise ValueError(f"unknown schema {schema!r}")
    return MATRIX_A if schema == "k12" else MATRIX_A + MATRIX_B


def _iso_utc(epoch_ms: int) -> str:
    return render_timestamp(epoch_ms)


def _iso_with_offset(epoch_ms: int, offset_hours: int) -> str:
    shifted = datetime.fromtimestamp(epoch_ms / 1000, tz=timezone(timedelta(hours=offset_hours)))
    return shifted.strftime("%Y-%m-%dT%H:%M:%S") + f"{offset_hours:+03d}:00"


def make_base_event(index: int, schema: str, rng: random.Random) -> dict[str, Any]:
    """Deterministic raw event; the single source of truth for tests and the funnel."""
    epoch_ms = int(VND_PERIOD_START.timestamp() * 1000) + index * 60_000
    amount = (1_000 + index % 500) * 1_000  # major units, divisible by 1000 for M8
    event: dict[str, Any] = {
        "idem_key": f"evt-2026-{index:05d}",
        "source_seq": index + 1,
        "beneficiary_code": f"SSC-HN-{index % 97 + 1:03d}",
        "obligation_ref": f"INV-2026-{index % 997:04d}",
        "payer_id": f"PAYER-{index % 389:04d}",
        "amount": amount,
        "channel": rng.choice(CHANNELS),
        "timestamp": _iso_utc(epoch_ms),
        "status": "countersigned",
        "ingestion_auth_tag": hashlib.sha256(f"auth-tag:{index}".encode()).hexdigest(),
        "metadata": {
            "unit": "vnd",
            "tz": "UTC",
            # P02.1: schema v1.1 (frozen) declares metadata.schema_version as the closed enum
            # {k12_core, e9_extended}; the previous stamp "1.0" violated it. The P02.1 prompt said
            # "1.1", which is not in the enum either, so the schema-appropriate value is used and the
            # discrepancy is recorded in TASK_REPORT_P02_1.md.
            "schema_version": "k12_core" if schema == "k12" else "e9_extended",
        },
    }
    if schema == "e9":
        event.update(
            semester=rng.choice(["2026-1", "2026-2"]),
            faculty_code=rng.choice(["FEE", "FBA", "FIT"]),
            university_id=f"UNI-{index % 40 + 1:04d}",
            meter_id=f"MTR{index % 9999:04d}A",
            bill_period="2026-05",
            utility_type=rng.choice(list(UTILITY_TYPES)),
        )
    return event


def _meta(mutator: str, *, intended_verdict: str, expected_stage: str = "accepted",
          notes: str = "") -> dict[str, Any]:
    info = MUTATOR_INFO[mutator]
    return {
        "class": f"{mutator} {info['name']}",
        "mutator": mutator,
        "target": info["target"],
        "intended_verdict": intended_verdict,
        "intended_eq": {"Eq": True, "Neq": False}.get(intended_verdict),
        "expected_stage": expected_stage,
        "notes": notes,
    }

#: Composed/decomposed sample for M2 (the two forms are different byte strings, same text).
UNICODE_SAMPLE = "Nguyễn Văn An"
UNICODE_SAMPLE_NFD = unicodedata.normalize("NFD", UNICODE_SAMPLE)
assert UNICODE_SAMPLE != UNICODE_SAMPLE_NFD, "NFD sample must differ in bytes from NFC"
assert nfc(UNICODE_SAMPLE_NFD) == UNICODE_SAMPLE, "NFC(NFD(x)) must return the composed form"


def mutate(
    mutator: str,
    base: Mapping[str, Any],
    rng: random.Random,
    *,
    index: int = 0,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Return ``(doc_a, doc_b, meta)`` for one ``(base, mutator)`` pair."""
    if mutator not in MUTATOR_INFO:
        raise ValueError(f"unknown mutator {mutator!r}")
    epoch_ms = parse_timestamp(base["timestamp"], base.get("metadata", {}))
    amount_major = int(base["amount"])

    if mutator == "M1":
        a, b = copy.deepcopy(dict(base)), copy.deepcopy(dict(base))
        a["timestamp"] = _iso_with_offset(epoch_ms, 7)
        b["timestamp"] = _iso_utc(epoch_ms)
        return a, b, _meta("M1", intended_verdict="Eq", notes="+07:00 vs Z, same instant")

    if mutator == "M2":
        a, b = copy.deepcopy(dict(base)), copy.deepcopy(dict(base))
        a["beneficiary_code"] = nfc(UNICODE_SAMPLE)
        b["beneficiary_code"] = UNICODE_SAMPLE_NFD
        return a, b, _meta(
            "M2",
            intended_verdict="Eq",
            notes="NFC vs NFD text in the free-text beneficiary_code",
        )

    if mutator == "M3":
        a, b = copy.deepcopy(dict(base)), copy.deepcopy(dict(base))
        a["obligation_ref"] = None
        b.pop("obligation_ref", None)
        return a, b, _meta(
            "M3",
            intended_verdict="Eq",
            expected_stage="invalid",
            notes="null vs absent: both canonicalise to 'absent', which the schema rejects (required)",
        )

    if mutator == "M4":
        a, b = copy.deepcopy(dict(base)), copy.deepcopy(dict(base))
        a["amount"] = str(amount_major)
        b["amount"] = amount_major
        return a, b, _meta("M4", intended_verdict="Eq", notes="amount string vs integer")

    if mutator == "M5":
        a, b = copy.deepcopy(dict(base)), copy.deepcopy(dict(base))
        a["amount"] = f"{amount_major}.00"
        b["amount"] = f"{amount_major}.0"
        return a, b, _meta("M5", intended_verdict="Eq", notes="fixed-decimal variants")

    if mutator == "M6":
        a, b = copy.deepcopy(dict(base)), copy.deepcopy(dict(base))
        a["status"] = "paid"
        b["status"] = "PAID"
        return a, b, _meta("M6", intended_verdict="Eq", notes="enum case through the alias map")

    if mutator == "M7":
        a, b = copy.deepcopy(dict(base)), copy.deepcopy(dict(base))
        a["timestamp"] = _iso_utc(epoch_ms)
        # Only the *format* changes here (M1 owns the zone): the same wall clock in the same zone.
        utc_wall_clock = datetime.fromtimestamp(epoch_ms / 1000, tz=timezone.utc)
        b["timestamp"] = utc_wall_clock.strftime("%d/%m/%Y %H:%M:%S")
        b["metadata"] = dict(b.get("metadata", {}), date_format="DD/MM/YYYY HH:mm")
        return a, b, _meta(
            "M7",
            intended_verdict="Eq",
            notes="ISO Z vs declared DD/MM/YYYY HH:mm, same zone and instant",
        )

    if mutator == "M8":
        a, b = copy.deepcopy(dict(base)), copy.deepcopy(dict(base))
        if index % 2 == 0:
            a["amount"] = amount_major
            a["metadata"] = dict(a.get("metadata", {}), unit="vnd")
            b["amount"] = amount_major // 1_000
            b["metadata"] = dict(b.get("metadata", {}), unit="thousand_vnd")
            return a, b, _meta("M8", intended_verdict="Eq", notes="vnd vs thousand_vnd, scaled by metadata")
        b["metadata"] = {k: v for k, v in b.get("metadata", {}).items() if k != "unit"}
        return a, b, _meta(
            "M8",
            intended_verdict="Abstain",
            notes="metadata.unit removed: M8 cannot be decided, the BOO must abstain (§3)",
        )

    if mutator == "M9":
        a, b = copy.deepcopy(dict(base)), copy.deepcopy(dict(base))
        a["utility_type"] = "electricity"
        b["utility_type"] = "  electricity  "
        return a, b, _meta("M9", intended_verdict="Eq", notes="leading/trailing whitespace")

    if mutator == "M10":
        a, b = copy.deepcopy(dict(base)), copy.deepcopy(dict(base))
        a["bill_period"] = "2026-05"
        if index % 2 == 0:
            b["bill_period"] = {"year": 2026, "month": 5}
            return a, b, _meta(
                "M10",
                intended_verdict="Reject",
                expected_stage="reject",
                notes="compound bill_period without a month_format hint is ambiguous",
            )
        b["bill_period"] = {"year": 2026, "month": 5, "month_format": "zero_padded"}
        return a, b, _meta(
            "M10",
            intended_verdict="Eq",
            notes="compound bill_period with an explicit zero-padded month",
        )

    raise AssertionError(mutator)  # pragma: no cover


def build_pair(
    mutator: str,
    base: Mapping[str, Any],
    rng: random.Random,
    *,
    index: int = 0,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Alias kept for readability at the call sites (funnel + tests)."""
    return mutate(mutator, base, rng, index=index)

