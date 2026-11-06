"""T_S (typed transform) and E_S (encoder) — P01.2.

Pipeline position
-----------------
    raw event --T_S--> typed record --E_S--> canonical record (commitments) --> BOO (Rust)

``T_S`` is the *normalizer*: it applies every rule of ``docs/business_rules.md`` §2 that can be
decided from the event itself, and raises :class:`Reject` when a rule forbids the value. It never
abstains — abstention (``INSUFFICIENT_METADATA``) is a *verdict* decision and lives in the BOO.

``E_S`` is the *encoder*: it turns the typed record into the canonical schema record, replacing the
two business values by their field-level commitments

    h_payer  = sha256(S0 || payer_preimage_bytes).hex()
    h_amount = sha256(S0 || str(amount_minor_units).encode()).hex()

with the single development salt ``S0 = sha256("canon-drift/dev-salt/v1")`` for **both** fields
(P01.2 §1.2). The official salt-locking policy is frozen at P02.2; this module therefore has exactly
one salt constant and no randomness (acceptance A3).

Notes recorded for the Lead (see ``TASK_REPORT_P01_2.md``):

* the canonical timestamp is materialised as ISO 8601 UTC (`...Z`) because ``schema/k12_core.json``
  declares ``format: date-time``; the *instant* is the epoch-ms value required by ``business_rules``
  §2. The BOO accepts both representations and compares instants.
* amount canonicalisation is *major units → minor units* with ``scale = 2`` by default (so
  ``1000``, ``"1000.0"`` and ``"1000.00"`` are the same value, which is exactly what mutators M4/M5
  assert). The scale source (metadata key / pinned constant) is a P02.2 freeze item.
* raw-event keys that are pre-images rather than schema fields are ``payer_id`` and ``amount``;
  ``ingestion_auth_tag`` is transported as an already-attested hex64 value.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

# ---------------------------------------------------------------------------------------------
# Reject vocabulary (P01.2 §1.1). `Reject.reason` is the machine-readable code.
# ---------------------------------------------------------------------------------------------

SCHEMA_UNKNOWN = "SchemaUnknown"
AMBIGUOUS_COMPOUND = "AmbiguousCompound"
AMBIGUOUS_TIMESTAMP = "AmbiguousTimestamp"
TIMESTAMP_MISSING_TZ = "TimestampMissingTimezone"
AMOUNT_MALFORMED = "AmountMalformed"
AMOUNT_FRACTIONAL = "AmountFractional"
FIELD_EMPTY = "FieldEmpty"
FIELD_MALFORMED = "FieldMalformed"
SEQUENCE_MALFORMED = "SequenceMalformed"
STATUS_UNKNOWN = "StatusUnknown"
FIELD_TOO_LONG = "FieldTooLong"


class Reject(Exception):
    """A value the rules forbid. ``reason`` is stable and machine-readable."""

    def __init__(self, reason: str, detail: str = "") -> None:
        self.reason = reason
        self.detail = detail
        super().__init__(f"{reason}: {detail}" if detail else reason)


# ---------------------------------------------------------------------------------------------
# Field vocabularies — mirror schema/k12_core.json + schema/e9_extended.json (read-only for us).
# ---------------------------------------------------------------------------------------------

K12_FIELDS = (
    "idem_key",
    "source_seq",
    "beneficiary_code",
    "obligation_ref",
    "h_payer",
    "h_amount",
    "channel",
    "timestamp",
    "status",
    "ingestion_auth_tag",
)

E9_FIELDS = (
    "semester",
    "faculty_code",
    "university_id",
    "meter_id",
    "bill_period",
    "utility_type",
)

# Raw events carry the pre-images of the two commitments plus the metadata block.
PREIMAGE_FIELDS = ("payer_id", "amount")
METADATA_KEY = "metadata"

# Committed fields never appear in a raw event: they are produced by E_S.
NEVER_IN_RAW = ("h_payer", "h_amount")

# CR-0007(1) ratified alias table (Lead, 2026-11-07).
STATUS_ALIASES = {
    "countersigned": "COUNTERSIGNED",
    "paid": "COUNTERSIGNED",
    "settled": "COUNTERSIGNED",
    "completed": "COUNTERSIGNED",
    "provisional": "PROVISIONAL",
    "pending": "PROVISIONAL",
    "awaiting": "PROVISIONAL",
    "disputed": "DISPUTED",
    "rejected": "DISPUTED",
    "failed": "DISPUTED",
}

CHANNELS = ("bank_api", "ewallet_callback", "recon_file", "manual")
UTILITY_TYPES = ("electricity", "water", "internet", "tuition")

FIELD_PATTERNS = {
    "semester": re.compile(r"^[0-9]{4}-[12]$"),
    "faculty_code": re.compile(r"^[A-Z0-9]{3,6}$"),
    "university_id": re.compile(r"^UNI-[0-9]{4}$"),
    "meter_id": re.compile(r"^[A-Z0-9]{8}$"),
    "bill_period": re.compile(r"^[0-9]{4}-[0-9]{2}$"),
}

HEX64 = re.compile(r"^[a-f0-9]{64}$")
MAX_IDEM_KEY_LEN = 256
DEFAULT_AMOUNT_SCALE = 2
UNIT_MULTIPLIERS = {"vnd": 1, "dong": 1, "thousand_vnd": 1_000, "million_vnd": 1_000_000}

#: Development salt, P01 only (P01.2 §1.2). Frozen policy lands at P02.2.
S0 = hashlib.sha256(b"canon-drift/dev-salt/v1").digest()


def commitment(salt: bytes, canonical_value: str) -> str:
    """``sha256(salt || canonical_value)`` as lowercase hex (schema pattern ``^[a-f0-9]{64}$``)."""
    return hashlib.sha256(salt + canonical_value.encode("utf-8")).hexdigest()


def nfc(text: str) -> str:
    """NFC-normalise (M2) — the only Unicode normal form the campaign accepts."""
    return unicodedata.normalize("NFC", text)


# ---------------------------------------------------------------------------------------------
# Timestamp normalisation (M1 timezone, M7 date format) — business_rules §2 `timestamp`
# ---------------------------------------------------------------------------------------------

ISO_RE = re.compile(
    r"^(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})[T ]"
    r"(?P<hour>\d{2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?"
    r"(?:\.(?P<fraction>\d{1,6}))?(?P<tz>Z|[+-]\d{2}:\d{2})?$"
)
#: Day-first textual form (M7): only accepted when the event *declares* it.
DMY_RE = re.compile(
    r"^(?P<day>\d{2})/(?P<month>\d{2})/(?P<year>\d{4}) "
    r"(?P<hour>\d{2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?$"
)
DECLARED_DATE_FORMATS = {"DD/MM/YYYY HH:mm": "day_first"}
#: Fixed-offset table. Deliberately NOT ``zoneinfo``: the IANA database is an OS artifact, so
#: ``ZoneInfo("UTC")`` succeeds on Linux and fails on a Windows host without ``tzdata`` — that would
#: make ``T_S`` OS-dependent (exactly the class of drift this campaign is about). Only zones with no
#: DST transition are accepted, and the table is code, not environment data. Extending it is a
#: P02.2 freeze item.
ZONE_OFFSETS = {
    "UTC": 0,
    "GMT": 0,
    "Z": 0,
    "ETC/UTC": 0,
    "ASIA/HO_CHI_MINH": 7,
    "ASIA/SAIGON": 7,
    "ASIA/BANGKOK": 7,
    "ASIA/PHNOM_PENH": 7,
    "ASIA/VIENTIANE": 7,
}
FIXED_OFFSET = re.compile(r"^(?P<sign>[+-])(?P<hours>\d{2}):(?P<minutes>\d{2})$")


def _zone(meta: Mapping[str, Any]):
    """Resolve ``metadata.tz`` to a tzinfo; absent/unknown zone is a reject, never a guess."""
    name = str(meta.get("tz", "")).strip()
    if not name:
        raise Reject(TIMESTAMP_MISSING_TZ, "no offset in the value and no metadata.tz")
    key = name.upper()
    if key in ZONE_OFFSETS:
        hours = ZONE_OFFSETS[key]
        return timezone.utc if hours == 0 else timezone(timedelta(hours=hours))
    match = FIXED_OFFSET.match(name)
    if match:
        sign = 1 if match.group("sign") == "+" else -1
        delta = timedelta(hours=int(match.group("hours")), minutes=int(match.group("minutes")))
        return timezone(sign * delta)
    raise Reject(TIMESTAMP_MISSING_TZ, f"unsupported timezone {name!r} (see ZONE_OFFSETS)")


def _epoch_ms(moment: datetime) -> int:
    return int(moment.timestamp() * 1000)


def parse_timestamp(value: Any, meta: Mapping[str, Any]) -> int:
    """Return UTC epoch milliseconds, or raise :class:`Reject`."""
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise Reject(AMBIGUOUS_TIMESTAMP, f"{value!r} is not an integer epoch or a string")
    if isinstance(value, int):
        return value  # already epoch ms
    text = nfc(value).strip()
    iso = ISO_RE.match(text)
    if iso:
        parts = {
            name: int(iso.group(name) or 0)
            for name in ("year", "month", "day", "hour", "minute", "second")
        }
        fraction = iso.group("fraction") or ""
        micro = int(fraction.ljust(6, "0")) if fraction else 0
        tz_text = iso.group("tz")
        if tz_text is None:
            tzinfo = _zone(meta)
        elif tz_text in ("Z", "z"):
            tzinfo = timezone.utc
        else:
            tzinfo = _zone({"tz": tz_text})
        return _epoch_ms(datetime(**parts, microsecond=micro, tzinfo=tzinfo))
    day_first = DMY_RE.match(text)
    if day_first:
        declared = DECLARED_DATE_FORMATS.get(str(meta.get("date_format", "")).strip())
        if declared != "day_first":
            raise Reject(
                AMBIGUOUS_TIMESTAMP,
                f"{text!r} needs metadata.date_format='DD/MM/YYYY HH:mm'",
            )
        moment = datetime(
            year=int(day_first.group("year")),
            month=int(day_first.group("month")),
            day=int(day_first.group("day")),
            hour=int(day_first.group("hour")),
            minute=int(day_first.group("minute")),
            second=int(day_first.group("second") or 0),
            tzinfo=_zone(meta),
        )
        return _epoch_ms(moment)
    raise Reject(AMBIGUOUS_TIMESTAMP, text)


def render_timestamp(epoch_ms: int) -> str:
    """Canonical rendering for the schema (CR-0009): ISO 8601 UTC with exactly three ms digits."""
    moment = datetime.fromtimestamp(epoch_ms / 1000, tz=timezone.utc)
    # CR-0009 resolution authorises the three-digit form. The milliseconds are taken from the
    # instant rather than hard-coded to `.000` so a sub-second event is not silently re-rounded;
    # for whole-second events (the whole campaign corpus) the output is exactly `...:07.000Z`.
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"

# ---------------------------------------------------------------------------------------------
# Amount normalisation (M4 numeric typing, M5 decimal scale, M8 unit scaling)
# ---------------------------------------------------------------------------------------------

GROUPED_DOT = re.compile(r"^\d{1,3}(?:\.\d{3})+$")
GROUPED_COMMA = re.compile(r"^\d{1,3}(?:,\d{3})+$")
DECIMAL_DOT = re.compile(r"^\d+(?:\.\d{1,6})?$")
DECIMAL_COMMA = re.compile(r"^\d+,\d{1,6}$")


def _as_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise Reject(FIELD_MALFORMED, f"{field}: {value!r}")
    try:
        return int(value)
    except (TypeError, ValueError) as error:
        raise Reject(FIELD_MALFORMED, f"{field}: {value!r}") from error


def canonical_amount_minor_units(value: Any, meta: Mapping[str, Any]) -> int:
    """Canonical amount = integer **minor units**.

    The raw value is expressed in *major* units; ``metadata.amount_scale`` (default 2) converts to
    minor units, and ``metadata.unit`` scales the major value (M8). Binary floats are refused so the
    pre-image is never a platform-dependent float repr.
    """
    scale = _as_int(meta.get("amount_scale", DEFAULT_AMOUNT_SCALE), "amount_scale")
    if scale < 0 or scale > 6:
        raise Reject(FIELD_MALFORMED, f"amount_scale {scale}")
    unit = str(meta.get("unit", "")).strip().lower()
    if unit:
        if unit not in UNIT_MULTIPLIERS:
            raise Reject(FIELD_MALFORMED, f"unknown metadata.unit {unit!r}")
        multiplier = UNIT_MULTIPLIERS[unit]
    else:
        multiplier = 1  # the BOO abstains on the missing unit; T_S must not invent a scale claim

    if isinstance(value, bool) or isinstance(value, float):
        raise Reject(AMOUNT_MALFORMED, f"{value!r}: booleans and floats are not accepted")
    if isinstance(value, int):
        text = str(value)
    elif isinstance(value, str):
        text = nfc(value).replace("\u00a0", " ").replace(" ", "").strip()
    else:
        raise Reject(AMOUNT_MALFORMED, f"{type(value).__name__} is not an amount")
    if not text:
        raise Reject(AMOUNT_MALFORMED, "empty amount")

    try:
        if GROUPED_DOT.match(text):
            major = Decimal(text.replace(".", ""))
        elif GROUPED_COMMA.match(text):
            major = Decimal(text.replace(",", ""))
        elif DECIMAL_DOT.match(text):
            major = Decimal(text)
        elif DECIMAL_COMMA.match(text):
            major = Decimal(text.replace(",", "."))
        else:
            raise Reject(AMOUNT_MALFORMED, text)
    except InvalidOperation as error:  # pragma: no cover - guarded by the regexes above
        raise Reject(AMOUNT_MALFORMED, f"{text!r}: {error}") from error

    if major < 0:
        raise Reject(AMOUNT_MALFORMED, f"{text!r}: negative amounts are not modelled")
    minor = major * multiplier * (Decimal(10) ** scale)
    if minor != minor.to_integral_value():
        raise Reject(AMOUNT_FRACTIONAL, f"{text!r} does not resolve to whole minor units")
    return int(minor)


# ---------------------------------------------------------------------------------------------
# Field normalisers
# ---------------------------------------------------------------------------------------------

METADATA_FIELDS = ("unit", "tz", "schema_version", "date_format", "amount_scale")
#: Metadata that belongs to the *record*; ``date_format``/``amount_scale`` are parse hints that are
#: consumed by T_S and must not leak into the canonical record (otherwise two representations of the
#: same event would differ in a field the oracle does not compare).
BUSINESS_METADATA = ("unit", "tz", "schema_version")


def normalise_metadata(raw: Any) -> dict[str, Any]:
    """Keep the recognised metadata keys only (unknown keys are ignored, not rejected)."""
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise Reject(SCHEMA_UNKNOWN, "metadata must be an object")
    meta: dict[str, Any] = {}
    for key in METADATA_FIELDS:
        if key in raw and raw[key] is not None:
            meta[key] = raw[key]
    return meta


def _text(value: Any, field: str, *, allow_empty: bool = False, max_len: int | None = None) -> str:
    if not isinstance(value, str):
        raise Reject(FIELD_MALFORMED, f"{field}: {value!r} is not a string")
    text = nfc(value).strip()  # M9 whitespace + M2 Unicode, applied per field type
    if not text and not allow_empty:
        raise Reject(FIELD_EMPTY, field)
    if max_len is not None and len(text) > max_len:
        raise Reject(FIELD_TOO_LONG, f"{field}: {len(text)} > {max_len}")
    return text


def _hex64(value: Any, field: str) -> str:
    text = _text(value, field)
    lowered = text.lower()
    if not HEX64.match(lowered):
        raise Reject(FIELD_MALFORMED, f"{field}: not 64 lowercase hex characters")
    return lowered


def _canonical_status(value: Any) -> str:
    text = _text(value, "status").lower()
    canonical = STATUS_ALIASES.get(text)
    if canonical is None:
        raise Reject(
            STATUS_UNKNOWN,
            f"{text!r} is outside the ratified alias table (CR-0007(1))",
        )
    return canonical


def _canonical_bill_period(value: Any) -> str:
    """M10: a compound ``{year, month}`` is accepted only when the month format is declared."""
    if isinstance(value, Mapping):
        year = value.get("year")
        month = value.get("month")
        if isinstance(year, bool) or isinstance(month, bool) or not isinstance(year, int) or not isinstance(month, int):
            raise Reject(AMBIGUOUS_COMPOUND, "compound bill_period needs integer year and month")
        if value.get("month_format") != "zero_padded":
            raise Reject(
                AMBIGUOUS_COMPOUND,
                "compound bill_period without month_format='zero_padded' cannot be canonicalised",
            )
        if not 1 <= month <= 12:
            raise Reject(FIELD_MALFORMED, f"bill_period month {month}")
        return f"{year:04d}-{month:02d}"
    text = _text(value, "bill_period")
    if not FIELD_PATTERNS["bill_period"].match(text):
        raise Reject(FIELD_MALFORMED, f"bill_period: {text!r}")
    return text


# ---------------------------------------------------------------------------------------------
# T_S — typed transform (P01.2 §1.1)
# ---------------------------------------------------------------------------------------------


def _allowed_raw_keys(schema: str) -> set[str]:
    allowed = set(K12_FIELDS) | set(PREIMAGE_FIELDS) | {METADATA_KEY}
    if schema == "e9":
        allowed |= set(E9_FIELDS)
    return allowed


def T_S(doc: Mapping[str, Any], *, schema: str = "k12") -> dict[str, Any]:
    """Normalise a raw event into a typed record, or raise :class:`Reject`.

    Scope: every ``business_rules.md`` §2 rule that is decidable from the event itself. Missing
    business metadata is *not* an abstention here — abstention is a BOO verdict.
    """
    if schema not in {"k12", "e9"}:
        raise ValueError(f"unknown schema {schema!r}")
    if not isinstance(doc, Mapping):
        raise Reject(SCHEMA_UNKNOWN, "an event must be an object")

    allowed = _allowed_raw_keys(schema)
    for key in doc:
        if key in NEVER_IN_RAW or key not in allowed:
            # `schema` itself is an envelope key: inside a record it is an unknown field (P01.1b).
            raise Reject(SCHEMA_UNKNOWN, str(key))

    meta = normalise_metadata(doc.get(METADATA_KEY))
    typed: dict[str, Any] = {"schema": schema}

    # ---- K-12 core ---------------------------------------------------------------------------
    typed["idem_key"] = _text(doc.get("idem_key"), "idem_key", max_len=MAX_IDEM_KEY_LEN)
    source_seq = _as_int(doc.get("source_seq"), "source_seq")
    if source_seq < 1:
        raise Reject(SEQUENCE_MALFORMED, f"source_seq {source_seq} < 1")
    typed["source_seq"] = source_seq
    typed["beneficiary_code"] = _text(doc.get("beneficiary_code"), "beneficiary_code")

    obligation = doc.get("obligation_ref")
    if obligation is None:
        typed["obligation_ref"] = None  # M3: null is treated exactly like absent
    else:
        typed["obligation_ref"] = _text(obligation, "obligation_ref")

    typed["payer_preimage"] = _text(doc.get("payer_id"), "payer_id")
    typed["amount_minor_units"] = canonical_amount_minor_units(doc.get("amount"), meta)

    channel = _text(doc.get("channel"), "channel")
    if channel not in CHANNELS:
        raise Reject(FIELD_MALFORMED, f"channel: {channel!r}")
    typed["channel"] = channel

    typed["timestamp_ms"] = parse_timestamp(doc.get("timestamp"), meta)
    typed["status"] = _canonical_status(doc.get("status"))
    typed["ingestion_auth_tag"] = _hex64(doc.get("ingestion_auth_tag"), "ingestion_auth_tag")

    # ---- E9 domain ---------------------------------------------------------------------------
    if schema == "e9":
        typed["semester"] = _patterned(doc.get("semester"), "semester")
        typed["faculty_code"] = _patterned(doc.get("faculty_code"), "faculty_code")
        typed["university_id"] = _patterned(doc.get("university_id"), "university_id")
        typed["meter_id"] = _patterned(doc.get("meter_id"), "meter_id")
        typed["bill_period"] = _canonical_bill_period(doc.get("bill_period"))
        utility = _text(doc.get("utility_type"), "utility_type").lower()
        if utility not in UTILITY_TYPES:
            raise Reject(FIELD_MALFORMED, f"utility_type: {utility!r}")
        typed["utility_type"] = utility

    typed["metadata"] = {key: meta[key] for key in BUSINESS_METADATA if key in meta}
    return typed


def _patterned(value: Any, field: str) -> str:
    text = _text(value, field)
    if not FIELD_PATTERNS[field].match(text):
        raise Reject(FIELD_MALFORMED, f"{field}: {text!r}")
    return text


# ---------------------------------------------------------------------------------------------
# E_S — encoder (P01.2 §1.2)
# ---------------------------------------------------------------------------------------------


def E_S(
    typed: Mapping[str, Any],
    salt: bytes = S0,
    *,
    payer_salt: bytes | None = None,
    amount_salt: bytes | None = None,
) -> dict[str, Any]:
    """Encode a typed record as the canonical schema record with the two field commitments.

    ``salt`` exists for the P02.2 salt-locking policy; in P01 it is always the single development
    salt ``S0``. P03 adds the optional per-field overrides ``payer_salt``/``amount_salt`` so the
    frozen fixtures (which define a *separate* payer and amount salt) can be wired without touching
    any canonicalisation logic: when neither override is given the behaviour is byte-identical to
    before, so the sealed corpus and every golden vector are unaffected.
    """
    schema = typed["schema"]
    effective_payer_salt = S0 if payer_salt is None else payer_salt
    effective_amount_salt = S0 if amount_salt is None else amount_salt
    if payer_salt is None and amount_salt is None:
        effective_payer_salt = effective_amount_salt = salt
    record: dict[str, Any] = {
        "idem_key": typed["idem_key"],
        "source_seq": typed["source_seq"],
        "beneficiary_code": typed["beneficiary_code"],
        "h_payer": commitment(effective_payer_salt, typed["payer_preimage"]),
        "h_amount": commitment(effective_amount_salt, str(typed["amount_minor_units"])),
        "channel": typed["channel"],
        "timestamp": render_timestamp(typed["timestamp_ms"]),
        "status": typed["status"],
        "ingestion_auth_tag": typed["ingestion_auth_tag"],
    }
    if typed.get("obligation_ref") is not None:
        record["obligation_ref"] = typed["obligation_ref"]
    if schema == "e9":
        for field in E9_FIELDS:
            record[field] = typed[field]
    if typed.get("metadata"):
        record["metadata"] = dict(typed["metadata"])
    return record


def T_S_E_S(
    doc: Mapping[str, Any],
    *,
    schema: str = "k12",
    salt: bytes = S0,
    payer_salt: bytes | None = None,
    amount_salt: bytes | None = None,
) -> dict[str, Any]:
    """Convenience: ``E_S(T_S(doc))`` with the development salt (or explicit overrides)."""
    return E_S(T_S(doc, schema=schema), salt=salt, payer_salt=payer_salt, amount_salt=amount_salt)

