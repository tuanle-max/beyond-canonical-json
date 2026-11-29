"""R2C-R1 corrected conventional comparator: strict JSON -> JSON Schema -> procedural normalization -> JCS -> SHA-256.

Separately implemented same-team baseline. It does NOT import, call or wrap the proposed semantic engine.
Shared: rfc8785 (standards JCS library) and hashlib (SHA-256). Disclosed in OPEN_ISSUES.md.
"""
import base64
import binascii
import datetime as dt
import hashlib
import json
import re
import unicodedata
from decimal import Decimal, ROUND_HALF_UP, localcontext, InvalidOperation

import rfc8785
from jsonschema import Draft202012Validator

MAX_SAFE = 9007199254740991
REGISTRY = {"USD": 2, "EUR": 2, "VND": 0}
MALFORMED = ["JSON_MALFORMED", "DUPLICATE_KEY", "UNICODE_MALFORMED", "TIMESTAMP_MALFORMED", "SCALE_MALFORMED",
             "EVENT_ID_MALFORMED", "FIELD_TYPE_MALFORMED", "AMOUNT_MALFORMED"]
PROHIBITED = ["NEGATIVE_AMOUNT", "MONETARY_OVERFLOW", "UNSUPPORTED_CURRENCY", "SCALE_MISMATCH", "UNKNOWN_FIELD",
              "ALIAS_CONFLICT", "TIMESTAMP_OUT_OF_RANGE"]
ABSTAIN = ["MISSING_BENEFICIARY", "MISSING_EVENT_ID", "MISSING_CURRENCY", "MISSING_SCALE", "MISSING_AMOUNT",
           "MISSING_TIMESTAMP", "TIMESTAMP_MISSING_TZ"]
CATEGORY = {}
for r in MALFORMED:
    CATEGORY[r] = ("REJECT_MALFORMED", 0, MALFORMED.index(r))
for r in PROHIBITED:
    CATEGORY[r] = ("REJECT_PROHIBITED", 1, PROHIBITED.index(r))
for r in ABSTAIN:
    CATEGORY[r] = ("ABSTAIN_UNDERSPECIFIED", 2, ABSTAIN.index(r))

# JSON Schema document: structural constraints only. Fields whose violation has a specific normative reason
# (currency closure, scale registry, monetary grammar, timestamp grammar) are validated procedurally so the
# reason taxonomy and precedence stay exact. Division of responsibility is documented in RULE_COVERAGE.md.
SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "urn:bcj:r2c:drtea-payment:1",
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "event_id": {"type": "string"},
        "timestamp": {"type": ["string", "integer"]},
        "amount": {"type": ["string", "integer", "number"]},
        "currency": {"type": "string"},
        "cur": {"type": "string"},
        "scale": {"type": ["integer", "string", "number", "boolean"]},
        "beneficiary_code": {"type": ["string", "null"]},
        "beneficiary": {"type": ["string", "null"]},
        "obligation_ref": {"type": ["string", "null"]},
    },
}
_VALIDATOR = Draft202012Validator(SCHEMA)
EVENT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,256}$")
ISO_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,6}))?(Z|[+-]\d{2}:\d{2})?\Z")  # F-R2C-03
DECIMAL_RE = re.compile(r"^(0|[1-9][0-9]*)(?:\.([0-9]{1,6}))?$")
PRINTABLE = set(chr(c) for c in range(0x20, 0x7F))


class Reject(Exception):
    def __init__(self, reason):
        self.reason = reason


class Abstain(Exception):
    def __init__(self, reason):
        self.reason = reason


def _dup_hook(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise Reject("DUPLICATE_KEY")
        d[k] = v
    return d


def stage_parse(raw):
    """A. Strict JSON parsing."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Reject("JSON_MALFORMED")
    try:
        obj = json.loads(text, object_pairs_hook=_dup_hook, parse_float=lambda s: ("dec", s), parse_int=int,
                         parse_constant=lambda c: (_ for _ in ()).throw(Reject("JSON_MALFORMED")))  # F-R2C-01
    except Reject:
        raise
    except ValueError:
        raise Reject("JSON_MALFORMED")
    if not isinstance(obj, dict):
        raise Reject("JSON_MALFORMED")
    return obj


def stage_schema(obj):
    """B. JSON Schema validation with a real pinned validator (Draft 2020-12)."""
    errs = sorted(_VALIDATOR.iter_errors(obj), key=lambda e: (list(e.absolute_path), e.validator))
    out = []
    for e in errs:
        if e.validator == "additionalProperties":
            out.append("UNKNOWN_FIELD")
        elif e.validator == "type" and list(e.absolute_path) == []:
            out.append("FIELD_TYPE_MALFORMED")
        else:
            out.append("FIELD_TYPE_MALFORMED")
    return out


def _nfc_ok(s):
    """Strict Unicode validity: no C0/C1 controls, no unpaired surrogates; NFC applied on admission."""
    for ch in s:
        o = ord(ch)
        if o < 0x20 or 0x7F <= o <= 0x9F:
            raise Reject("UNICODE_MALFORMED")
        if 0xD800 <= o <= 0xDFFF:
            raise Reject("UNICODE_MALFORMED")
    return unicodedata.normalize("NFC", s)


def _alias(obj, primary, alias, missing, normalize=None):
    """F-R2C-02: every supplied alias is validated independently, then compared after normalization."""
    pairs = [(k, obj[k]) for k in (primary, alias) if k in obj]
    if not pairs:
        raise Abstain(missing)
    vals = []
    for k, v in pairs:
        vals.append(normalize(k, v) if normalize else v)
    if len(vals) == 2 and vals[0] != vals[1]:
        raise Reject("ALIAS_CONFLICT")
    return vals[0]


def _cur_validate(_k, v):
    if not isinstance(v, str):
        raise Reject("FIELD_TYPE_MALFORMED")
    if not re.match(r"^[A-Z]{3}\Z", v) or v not in REGISTRY:
        raise Reject("UNSUPPORTED_CURRENCY")
    return v


def _norm_currency(obj):
    return _alias(obj, "currency", "cur", "MISSING_CURRENCY", _cur_validate)


def _norm_scale(obj, cur):
    if "scale" not in obj or obj["scale"] is None:
        raise Abstain("MISSING_SCALE")
    v = obj["scale"]
    if isinstance(v, bool) or not isinstance(v, int):
        raise Reject("SCALE_MALFORMED")
    if v != REGISTRY[cur]:
        raise Reject("SCALE_MISMATCH")
    return v


def _norm_timestamp(obj):
    if "timestamp" not in obj or obj["timestamp"] is None:
        raise Abstain("MISSING_TIMESTAMP")
    v = obj["timestamp"]
    if isinstance(v, bool) or isinstance(v, float):
        raise Reject("TIMESTAMP_MALFORMED")
    if isinstance(v, int):
        if v < -MAX_SAFE or v > MAX_SAFE:
            raise Reject("TIMESTAMP_OUT_OF_RANGE")
        return v
    if not isinstance(v, str):
        raise Reject("TIMESTAMP_MALFORMED")
    m = ISO_RE.match(v)
    if not m:
        raise Reject("TIMESTAMP_MALFORMED")
    y, mo, d, hh, mm, ss, frac, off = m.groups()
    if off is None:
        raise Abstain("TIMESTAMP_MISSING_TZ")
    if int(ss) == 60:
        raise Reject("TIMESTAMP_MALFORMED")
    try:
        base = dt.datetime(int(y), int(mo), int(d), int(hh), int(mm), int(ss), tzinfo=dt.timezone.utc)
    except ValueError:
        raise Reject("TIMESTAMP_MALFORMED")
    if off != "Z":
        sign = 1 if off[0] == "+" else -1
        oh, om = int(off[1:3]), int(off[4:6])
        if om not in (0, 15, 30, 45) or oh > 23:
            raise Reject("TIMESTAMP_MALFORMED")
        base = base.replace(tzinfo=dt.timezone(sign * dt.timedelta(hours=oh, minutes=om)))
    epoch = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
    delta = base - epoch
    ms = delta.days * 86400000 + delta.seconds * 1000
    if frac:
        ms += int(frac.ljust(6, "0")) // 1000
    if ms < -MAX_SAFE or ms > MAX_SAFE:
        raise Reject("TIMESTAMP_OUT_OF_RANGE")
    return ms


def _norm_amount(obj, scale):
    if "amount" not in obj or obj["amount"] is None:
        raise Abstain("MISSING_AMOUNT")
    v = obj["amount"]
    if isinstance(v, bool):
        raise Reject("AMOUNT_MALFORMED")
    if isinstance(v, tuple):                      # F-R2C-01: exact decimal JSON token, never binary float
        s = v[1]
        if "e" in s or "E" in s:
            raise Reject("AMOUNT_MALFORMED")
    elif isinstance(v, str):
        s = v
        if "e" in s or "E" in s:
            raise Reject("AMOUNT_MALFORMED")
    elif isinstance(v, int):
        s = str(v)
        if len(s.lstrip("-")) > 16:
            raise Reject("AMOUNT_MALFORMED")
    else:
        raise Reject("AMOUNT_MALFORMED")
    if s.startswith("-"):
        raise Reject("NEGATIVE_AMOUNT")
    if len(s) > 24:
        raise Reject("AMOUNT_MALFORMED")
    m = DECIMAL_RE.match(s)
    if not m or m.group(0) != s:                  # F-R2C-04: full-string lexical bound
        raise Reject("AMOUNT_MALFORMED")
    if len(m.group(1)) > 16 or len(m.group(2) or "") > 6:
        raise Reject("AMOUNT_MALFORMED")
    try:
        with localcontext() as ctx:
            ctx.prec = 60
            minor = (Decimal(s) * (Decimal(10) ** scale)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        raise Reject("AMOUNT_MALFORMED")
    if minor < 0:
        raise Reject("NEGATIVE_AMOUNT")
    if minor > MAX_SAFE:
        raise Reject("MONETARY_OVERFLOW")
    return int(minor)


def _ben_validate(_k, v):
    if v is None:
        raise Abstain("MISSING_BENEFICIARY")
    if not isinstance(v, str):
        raise Reject("FIELD_TYPE_MALFORMED")
    n = _nfc_ok(v)
    if n == "":
        raise Reject("FIELD_TYPE_MALFORMED")
    return n


def _norm_beneficiary(obj):
    return _alias(obj, "beneficiary_code", "beneficiary", "MISSING_BENEFICIARY", _ben_validate)


def _norm_event_id(obj):
    if "event_id" not in obj or obj["event_id"] is None:
        raise Abstain("MISSING_EVENT_ID")
    v = obj["event_id"]
    if not isinstance(v, str):
        raise Reject("FIELD_TYPE_MALFORMED")
    if not EVENT_ID_RE.match(v):
        raise Reject("EVENT_ID_MALFORMED")
    return v


def _norm_ref(obj):
    if "obligation_ref" not in obj or obj["obligation_ref"] is None:
        return None
    v = obj["obligation_ref"]
    if not isinstance(v, str):
        raise Reject("FIELD_TYPE_MALFORMED")
    if not (1 <= len(v) <= 256) or any(ch not in PRINTABLE for ch in v):
        raise Reject("FIELD_TYPE_MALFORMED")
    return v


def _precedence(reasons):
    best = None
    for r in reasons:
        _cat, crank, rrank = CATEGORY[r]
        if best is None or (crank, rrank) < best[0]:
            best = ((crank, rrank), r)
    return best[1] if best else None


def adjudicate(raw):
    """C/D/E: normalize -> JCS -> SHA-256. Returns a decision record; never consults the oracle."""
    res = {"admission": None, "reason_code": None, "typed": None, "eligible": None,
           "canonical_bytes": None, "canonical_sha256": None, "schema_errors": []}
    try:
        obj = stage_parse(raw)
    except Reject as e:
        res.update(admission="REJECT_MALFORMED", reason_code=e.reason)
        return res
    schema_reasons = stage_schema(obj)
    res["schema_errors"] = schema_reasons
    reasons, values = [], {}
    try:
        values["cur"] = _norm_currency(obj)
    except (Reject, Abstain) as e:
        reasons.append(e.reason)
    for key, fn in (("eid", _norm_event_id), ("bc", _norm_beneficiary), ("ref", _norm_ref)):
        try:
            values[key] = fn(obj)
        except (Reject, Abstain) as e:
            reasons.append(e.reason)
    try:
        values["t"] = _norm_timestamp(obj)
    except (Reject, Abstain) as e:
        reasons.append(e.reason)
    if "cur" in values:
        try:
            _norm_scale(obj, values["cur"])
            values["minor"] = _norm_amount(obj, REGISTRY[values["cur"]])
        except (Reject, Abstain) as e:
            reasons.append(e.reason)
    else:
        try:
            _norm_amount(obj, 2)
        except (Reject, Abstain) as e:
            reasons.append(e.reason)
        if obj.get("scale") is not None:
            try:
                _norm_scale(obj, "USD")
            except (Reject, Abstain) as e:
                reasons.append(e.reason)
    reasons.extend(schema_reasons)
    reason = _precedence(reasons)
    if reason is not None:
        res.update(admission=CATEGORY[reason][0], reason_code=reason)
        return res
    out = {"eid": values["eid"], "t": values["t"], "minor": values["minor"], "cur": values["cur"],
           "bc": values["bc"], "ref": values.get("ref")}
    canon = rfc8785.dumps(out)
    res.update(admission="ACCEPT", reason_code=None, typed=out, eligible=out,
               canonical_bytes=canon, canonical_sha256=hashlib.sha256(canon).hexdigest())
    return res


def leaf_digest(canonical_bytes, pid_hex, cd_hex):
    """D/E: same construction rule as the frozen P03 leaf (domain 0x00 0x03). Disclosed reuse of a rule,
    not of engine code."""
    return hashlib.sha256(b"\x00\x03" + bytes.fromhex(pid_hex) + bytes.fromhex(cd_hex)
                          + canonical_bytes).hexdigest()


def _k(n):
    k = 1
    while k * 2 < n:
        k *= 2
    return k


def _node(l, r):
    return hashlib.sha256(b"\x01" + l + r).digest()


def _mth(leaves):
    n = len(leaves)
    if n == 0:
        return hashlib.sha256(b"\x02\x00").digest()
    if n == 1:
        return leaves[0]
    k = _k(n)
    return _node(_mth(leaves[:k]), _mth(leaves[k:]))


def ordered_multiset_root(leaf_hexes):
    """Ordered-multiset commitment over admitted leaves (repeated leaf == extra occurrence)."""
    if not leaf_hexes:                             # F-R2C-05: normative empty root
        return hashlib.sha256(b"\x02\x00").hexdigest()
    return _mth([bytes.fromhex(h) for h in leaf_hexes]).hex()


