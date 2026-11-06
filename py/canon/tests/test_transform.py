"""Rule tests for ``T_S`` / ``E_S`` (P01.2 §1.3, acceptance A3/A4).

Every reject reason and every normalisation of ``business_rules.md`` §2 that ``T_S`` implements has
at least one test here. The tests import the package by path (``py/`` on ``sys.path``) because the
repository root package name ``py`` shadows an unrelated installed module.
"""

from __future__ import annotations

import hashlib
import pathlib
import sys
import unicodedata

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "py"))

from canon.transform import (  # noqa: E402
    AMBIGUOUS_COMPOUND,
    AMBIGUOUS_TIMESTAMP,
    AMOUNT_FRACTIONAL,
    AMOUNT_MALFORMED,
    FIELD_EMPTY,
    FIELD_MALFORMED,
    FIELD_TOO_LONG,
    SCHEMA_UNKNOWN,
    SEQUENCE_MALFORMED,
    STATUS_UNKNOWN,
    TIMESTAMP_MISSING_TZ,
    E_S,
    S0,
    T_S,
    Reject,
    canonical_amount_minor_units,
    commitment,
    render_timestamp,
)

HEX_A = "a" * 64


def base_event(**overrides):
    """A valid raw event; ``overrides`` replace top-level keys, ``None`` deletes them."""
    event = {
        "idem_key": "evt-2026-00001",
        "source_seq": 7,
        "beneficiary_code": "SSC-HN-001",
        "obligation_ref": "INV-2026-0007",
        "payer_id": "PAYER-0001",
        "amount": 1_500_000,
        "channel": "bank_api",
        "timestamp": "2026-05-14T09:31:07Z",
        "status": "COUNTERSIGNED",
        "ingestion_auth_tag": HEX_A,
        "metadata": {"unit": "vnd", "tz": "UTC", "schema_version": "k12_core"},
    }
    for key, value in overrides.items():
        if value is None:
            event.pop(key, None)
        else:
            event[key] = value
    return event


def e9_event(**overrides):
    event = base_event(**overrides)
    event.setdefault("semester", "2026-1")
    event.setdefault("faculty_code", "FEE")
    event.setdefault("university_id", "UNI-0007")
    event.setdefault("meter_id", "MTR00A17")
    event.setdefault("bill_period", "2026-05")
    event.setdefault("utility_type", "electricity")
    return event


# ------------------------------------------------------------------ timestamp (M1 / M7)
# 2026-05-14T09:31:07Z — verified independently (see P01.1 report §13 / python datetime).
TS_MS = 1_778_751_067_000


def test_timestamp_z_is_epoch_ms():
    assert T_S(base_event())["timestamp_ms"] == TS_MS


def test_timestamp_offset_is_the_same_instant():
    assert T_S(base_event(timestamp="2026-05-14T16:31:07+07:00"))["timestamp_ms"] == TS_MS


def test_timestamp_space_separator_is_accepted():
    assert T_S(base_event(timestamp="2026-05-14 09:31:07Z"))["timestamp_ms"] == TS_MS


def test_timestamp_without_offset_uses_declared_zone():
    # No offset in the value: the declared zone decides. 09:31:07 at UTC == TS_MS.
    typed = T_S(base_event(timestamp="2026-05-14T09:31:07"))
    assert typed["timestamp_ms"] == TS_MS
    # …and the same wall clock in +07:00 is seven hours earlier as an instant.
    shifted = T_S(
        base_event(
            timestamp="2026-05-14T09:31:07",
            metadata={"unit": "vnd", "tz": "+07:00"},
        )
    )
    assert shifted["timestamp_ms"] == TS_MS - 7 * 3_600_000


def test_timestamp_without_offset_and_without_zone_is_rejected():
    with pytest.raises(Reject) as error:
        T_S(base_event(timestamp="2026-05-14T16:31:07", metadata={"unit": "vnd"}))
    assert error.value.reason == TIMESTAMP_MISSING_TZ


def test_day_first_format_requires_the_declared_format():
    with pytest.raises(Reject) as error:
        T_S(base_event(timestamp="14/05/2026 09:31:07"))
    assert error.value.reason == AMBIGUOUS_TIMESTAMP

    typed = T_S(
        base_event(
            timestamp="14/05/2026 09:31:07",
            metadata={"unit": "vnd", "tz": "UTC", "date_format": "DD/MM/YYYY HH:mm"},
        )
    )
    assert typed["timestamp_ms"] == TS_MS


def test_nonsense_timestamp_is_ambiguous_not_guessed():
    with pytest.raises(Reject) as error:
        T_S(base_event(timestamp="11/03"))
    assert error.value.reason == AMBIGUOUS_TIMESTAMP


def test_integer_timestamp_is_epoch_ms_passthrough():
    assert T_S(base_event(timestamp=TS_MS))["timestamp_ms"] == TS_MS


def test_render_timestamp_is_iso_utc_z():
    assert render_timestamp(TS_MS) == "2026-05-14T09:31:07.000Z"


# ------------------------------------------------------------------ amount (M4 / M5 / M8)
META = {"unit": "vnd"}


@pytest.mark.parametrize(
    "raw",
    [1_500_000, "1500000", "1.500.000", "1,500,000", "1 500 000", "1500000.0", "1500000.00", "1500000,00"],
)
def test_amount_representations_collapse(raw):
    assert canonical_amount_minor_units(raw, META) == 150_000_000


def test_amount_unit_scaling():
    assert canonical_amount_minor_units(1500, {"unit": "thousand_vnd"}) == 150_000_000
    assert canonical_amount_minor_units(1_500_000, {"unit": "vnd"}) == 150_000_000


def test_amount_fractional_below_minor_unit_is_rejected():
    with pytest.raises(Reject) as error:
        canonical_amount_minor_units("1500000.001", META)
    assert error.value.reason == AMOUNT_FRACTIONAL


@pytest.mark.parametrize("raw", ["abc", "", 1.5, True, None, "12..34"])
def test_amount_malformed_is_rejected(raw):
    with pytest.raises(Reject) as error:
        canonical_amount_minor_units(raw, META)
    assert error.value.reason == AMOUNT_MALFORMED


def test_amount_negative_is_rejected():
    with pytest.raises(Reject) as error:
        canonical_amount_minor_units("-5", META)
    assert error.value.reason == AMOUNT_MALFORMED


def test_amount_unknown_unit_is_rejected_not_scaled():
    with pytest.raises(Reject) as error:
        canonical_amount_minor_units(10, {"unit": "ox"})
    assert error.value.reason == FIELD_MALFORMED


# ------------------------------------------------------------------ T_S: schema envelope (§3)
def test_unknown_top_level_key_is_rejected():
    with pytest.raises(Reject) as error:
        T_S(base_event(favourite_colour="blue"))
    assert error.value.reason == SCHEMA_UNKNOWN


def test_schema_key_inside_a_record_is_rejected():
    with pytest.raises(Reject) as error:
        T_S(base_event(schema="k12"))
    assert error.value.reason == SCHEMA_UNKNOWN


def test_commitment_fields_are_not_inputs():
    with pytest.raises(Reject) as error:
        T_S(base_event(h_amount=HEX_A))
    assert error.value.reason == SCHEMA_UNKNOWN


def test_e9_domain_keys_are_not_k12_inputs():
    with pytest.raises(Reject) as error:
        T_S(base_event(semester="2026-1"))
    assert error.value.reason == SCHEMA_UNKNOWN


# ------------------------------------------------------------------ T_S: field rules (§2)
def test_empty_idem_key_is_rejected():
    with pytest.raises(Reject) as error:
        T_S(base_event(idem_key="   "))
    assert error.value.reason == FIELD_EMPTY


def test_idem_key_length_cap():
    with pytest.raises(Reject) as error:
        T_S(base_event(idem_key="x" * 257))
    assert error.value.reason == FIELD_TOO_LONG


def test_source_seq_below_one_is_rejected():
    with pytest.raises(Reject) as error:
        T_S(base_event(source_seq=0))
    assert error.value.reason == SEQUENCE_MALFORMED


def test_status_outside_alias_table_is_rejected_by_t_s():
    with pytest.raises(Reject) as error:
        T_S(base_event(status="MYSTERY"))
    assert error.value.reason == STATUS_UNKNOWN


@pytest.mark.parametrize(
    ("raw", "canonical"),
    [
        ("paid", "COUNTERSIGNED"),
        (" settled ", "COUNTERSIGNED"),
        ("pending", "PROVISIONAL"),
        ("FAILED", "DISPUTED"),
    ],
)
def test_status_alias_table_is_applied(raw, canonical):
    assert T_S(base_event(status=raw))["status"] == canonical


def test_channel_must_be_the_closed_enum():
    with pytest.raises(Reject) as error:
        T_S(base_event(channel="carrier_pigeon"))
    assert error.value.reason == FIELD_MALFORMED


def test_auth_tag_must_be_hex64_and_is_lowercased():
    assert T_S(base_event(ingestion_auth_tag="A" * 64))["ingestion_auth_tag"] == "a" * 64
    with pytest.raises(Reject) as error:
        T_S(base_event(ingestion_auth_tag="abc"))
    assert error.value.reason == FIELD_MALFORMED


def test_null_obligation_ref_becomes_absent():
    assert T_S(base_event(obligation_ref=None))["obligation_ref"] is None
    assert "obligation_ref" in T_S(base_event())


def test_unicode_is_nfc_normalised():
    decomposed = unicodedata.normalize("NFD", "Nguyễn Văn An")
    typed = T_S(base_event(beneficiary_code=decomposed))
    assert typed["beneficiary_code"] == "Nguyễn Văn An"
    assert unicodedata.is_normalized("NFC", typed["beneficiary_code"])


def test_whitespace_is_trimmed_per_field():
    typed = T_S(base_event(beneficiary_code="  SSC-HN-001  ", channel=" bank_api "))
    assert typed["beneficiary_code"] == "SSC-HN-001"
    assert typed["channel"] == "bank_api"



# ------------------------------------------------------------------ T_S: E9 domain (M10)
def test_compound_bill_period_needs_the_month_format_hint():
    with pytest.raises(Reject) as error:
        T_S(e9_event(bill_period={"year": 2026, "month": 5}), schema="e9")
    assert error.value.reason == AMBIGUOUS_COMPOUND

    typed = T_S(
        e9_event(bill_period={"year": 2026, "month": 5, "month_format": "zero_padded"}),
        schema="e9",
    )
    assert typed["bill_period"] == "2026-05"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("semester", "2026-3"),
        ("faculty_code", "fe"),
        ("university_id", "UNI-7"),
        ("meter_id", "MTR00A1"),
        ("bill_period", "2026-5"),
        ("utility_type", "gas"),
    ],
)
def test_e9_domain_patterns(field, value):
    with pytest.raises(Reject) as error:
        T_S(e9_event(**{field: value}), schema="e9")
    assert error.value.reason == FIELD_MALFORMED


def test_e9_record_requires_the_domain_fields():
    with pytest.raises(Reject):
        T_S(base_event(), schema="e9")


# ------------------------------------------------------------------ E_S (§1.2, A3)
def test_e_s_uses_the_single_development_salt():
    assert S0 == hashlib.sha256(b"canon-drift/dev-salt/v1").digest()
    typed = T_S(base_event())
    encoded = E_S(typed)
    assert encoded["h_payer"] == commitment(S0, "PAYER-0001")
    assert encoded["h_amount"] == commitment(S0, str(150_000_000))
    assert encoded["h_payer"] == hashlib.sha256(S0 + b"PAYER-0001").hexdigest()
    assert encoded["h_amount"] == hashlib.sha256(S0 + b"150000000").hexdigest()


def test_e_s_is_deterministic_and_salt_is_explicit():
    typed = T_S(base_event())
    assert E_S(typed) == E_S(typed)
    other = E_S(typed, salt=hashlib.sha256(b"other").digest())
    assert other["h_amount"] != E_S(typed)["h_amount"]
    assert other["idem_key"] == E_S(typed)["idem_key"]


def test_e_s_omits_absent_obligation_ref_and_renders_utc():
    encoded = E_S(T_S(base_event(obligation_ref=None)))
    assert "obligation_ref" not in encoded
    assert encoded["timestamp"] == "2026-05-14T09:31:07.000Z"


def test_e_s_copies_e9_domain_and_metadata():
    encoded = E_S(T_S(e9_event(), schema="e9"))
    for field in (
        "semester",
        "faculty_code",
        "university_id",
        "meter_id",
        "bill_period",
        "utility_type",
    ):
        assert field in encoded
    assert encoded["metadata"]["unit"] == "vnd"


def test_e_s_output_matches_the_committed_schema():
    """The encoder output must be schema-valid, otherwise the funnel measures nothing."""
    from canon.schema_validator import validate_e9, validate_k12

    assert validate_k12(E_S(T_S(base_event())))
    assert validate_e9(E_S(T_S(e9_event(), schema="e9")))


def test_no_json_module_in_the_crypto_path():
    """Guard (acceptance A4): the crypto path never serialises with ``json.dumps``."""
    for name in ("transform.py", "mutators.py"):
        source = (REPO_ROOT / "py" / "canon" / name).read_text(encoding="utf-8")
        assert "json.dumps(" not in source, name
        assert not any(line.startswith("import json") for line in source.splitlines()), name

