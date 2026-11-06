"""Guard tests introduced by P01.2b-FULL (BƯỚC 2, CR-0009).

Each guard pins a decision that is easy to lose silently:

2.1 no ``zoneinfo`` import anywhere under ``py/canon`` (the OS tz database made T_S host-dependent);
2.2 a record fed **straight into the oracle** (bypassing T_S) with an unknown status still yields
    ``Neq StatusUnknown`` — the layering rule of business_rules §7;
2.3 ``E_S`` renders the timestamp with exactly three millisecond digits (CR-0009);
2.4 the oracle rejects a ``0x``-prefixed commitment (strict hex64, P01.1b) — checked through the CLI
    because the Rust type is out of reach from Python;
2.5 the §2.S status-code registry accepts int/bytes/alias and rejects everything else.

2.2 and 2.4 need the Rust oracle. It is a Linux binary in this repository, so the tests reuse
``scripts/canonlint._boo_batch`` (host binary when executable, otherwise the Linux container).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import re
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "py"))

from canon import pipeline, transform  # noqa: E402

_spec = importlib.util.spec_from_file_location("canonlint", REPO_ROOT / "scripts" / "canonlint.py")
assert _spec and _spec.loader
canonlint = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(canonlint)

ZONEINFO_IMPORT = re.compile(r"^\s*(import|from)\s+zoneinfo\b", re.MULTILINE)
HEX64 = "a" * 64
BASE_RECORD = {
    "idem_key": "evt-direct-0001",
    "source_seq": 1,
    "beneficiary_code": "SSC-HN-001",
    "obligation_ref": "INV-2026-0001",
    "h_payer": HEX64,
    "h_amount": "b" * 64,
    "channel": "bank_api",
    "timestamp": "2026-11-08T07:00:00Z",
    "status": "COUNTERSIGNED",
    "ingestion_auth_tag": "c" * 64,
    "metadata": {"unit": "vnd", "tz": "UTC", "schema_version": "1.0"},
}


def _oracle_verdict(pairs: list[tuple[str, str, str]]) -> dict[str, tuple[str, str]]:
    return canonlint._boo_batch(REPO_ROOT, pairs)


# ------------------------------------------------------------------------------------- 2.1
def test_no_zoneinfo_import_under_py_canon():
    """The IANA zone database is OS data; importing it would make T_S host-dependent (defect D6)."""
    package = REPO_ROOT / "py" / "canon"
    offenders: list[str] = []
    scanned = 0
    for path in sorted(package.rglob("*.py")):
        if "tests" in path.parts:
            continue
        scanned += 1
        text = path.read_text(encoding="utf-8")
        for match in ZONEINFO_IMPORT.finditer(text):
            line = text[: match.start()].count("\n") + 1
            offenders.append(f"{path.relative_to(REPO_ROOT).as_posix()}:{line}")
    assert scanned >= 5, f"only scanned {scanned} modules"
    assert offenders == [], f"zoneinfo imported at {offenders}"


# ------------------------------------------------------------------------------------- 2.2
def test_oracle_direct_feed_unknown_status_is_neq():
    """Bypass T_S: the oracle itself must answer Neq StatusUnknown for an unknown status."""
    payload = json.dumps({"a": dict(BASE_RECORD, status="WEIRD"), "b": BASE_RECORD})
    verdict, reason = _oracle_verdict([("DIRECT-WEIRD", "k12", payload)])["DIRECT-WEIRD"]
    assert verdict == "Neq", (verdict, reason)
    assert reason == "StatusUnknown", (verdict, reason)


# ------------------------------------------------------------------------------------- 2.3
def test_e_s_renders_three_millisecond_digits():
    doc = {
        "idem_key": "evt-ms-0001",
        "source_seq": 1,
        "beneficiary_code": "SSC-HN-001",
        "obligation_ref": "INV-2026-0001",
        "payer_id": "PAYER-0001",
        "amount": 1000,
        "channel": "bank_api",
        "timestamp": "2026-11-08T07:00:00Z",
        "status": "COUNTERSIGNED",
        "ingestion_auth_tag": HEX64,
        "metadata": {"unit": "vnd", "tz": "UTC", "schema_version": "k12_core"},
    }
    encoded = transform.E_S(transform.T_S(doc))
    assert encoded["timestamp"] == "2026-11-08T07:00:00.000Z"

    # a sub-second instant keeps its milliseconds instead of being re-rounded to .000
    sub_second = dict(doc, timestamp="2026-11-08T07:00:00.123Z")
    assert transform.E_S(transform.T_S(sub_second))["timestamp"] == "2026-11-08T07:00:00.123Z"


# ------------------------------------------------------------------------------------- 2.4
def test_oracle_rejects_hex64_with_0x_prefix():
    """Strict hex64 (P01.1b): a `0x` prefix must be a parse error, never silently accepted."""
    prefixed = dict(BASE_RECORD, h_payer="0x" + HEX64)
    payload = json.dumps({"a": prefixed, "b": prefixed})
    verdict, _reason = _oracle_verdict([("HEX-0X", "k12", payload)])["HEX-0X"]
    assert verdict.startswith("ParseError"), verdict


# ------------------------------------------------------------------------------------- 2.5
@pytest.mark.parametrize(
    ("code", "expected_byte"),
    [
        (1, b"\x01"),
        (255, b"\xff"),
        (b"\x02", b"\x02"),
        ("revoked", b"\x01"),
        ("  Suspended  ", b"\x02"),
        ("REINSTATED", b"\x03"),
    ],
)
def test_status_code_registry_accepts(code, expected_byte):
    nonce = b"\x00" * pipeline.HASH_SIZE
    assert pipeline.evolve_nonce(nonce, code) == hashlib.sha256(nonce + expected_byte).digest()


@pytest.mark.parametrize(
    "code", [256, -1, True, b"", b"\x01\x02", "paid", "REVOCATION", 1.5, None]
)
def test_status_code_registry_rejects_outside_values(code):
    with pytest.raises(ValueError):
        pipeline.evolve_nonce(b"\x00" * pipeline.HASH_SIZE, code)

