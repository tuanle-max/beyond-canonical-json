"""S1 (legacy + v2) and S2 (v1 + LP v2) pipeline adapters, the ``E_cut`` verifier, and the
golden-vector dispatcher — P01.3.

The adapters never re-implement a hash: every digest comes from ``canon.hashing`` (P00.4, frozen).
``pipeline`` only decides *which* formula applies, how a record is canonicalised into the pre-image,
and how a verifier picks the format for a batch index ``j`` against the cut-over ``E_cut``.

Formulas wired here (see ``py/canon/hashing.py`` for the frozen definitions)::

    S1 legacy leaf      H(0x00 || JCS({"seq","h","r","status"}))
    S1 internal node    H(0x01 || left || right)
    S1 root chain       H(0x02 || j:uint64_be || r_prev || merkle_root)
    S1 v2 leaf          H(0x00 || 0x02 || pid_32 || F_Pi(d))
    S2 v1 leaf          H(0x00 || cred_id || status_nonce)
    S2 v2 leaf          H(0x00 || 0x02 || epid_32 || LP(cred_id) || LP(status_nonce))
    nonce evolution     H(nonce || StatusCode)

where

* ``F_Pi(d)`` is the canonical byte string of a record — RFC 8785 JCS via the pinned ``rfc8785``
  wheel, never ``json.dumps`` (the P00.2 guard fails the build otherwise);
* ``LP(x) = uint16_be(len(x)) || x`` with ``len(x) <= 65535``;
* ``pid = sha256(JCS(manifest))`` and the manifest **must not** carry a ``pid`` of its own — the
  identifier is derived from the manifest, so a manifest that embeds it can never be verified;
* ``E_cut`` is the first batch index ``j`` committed under v2. ``j < E_cut`` ⇒ legacy/v1, i.e. the
  boundary is inclusive on the v2 side.

Framing note (acceptance P2): the S2 v2 pre-image is the reason the campaign claims
length-prefix-framing matters. Without ``LP`` the concatenation is ambiguous — ``("ab", "c")`` and
``("a", "bc")`` produce the same bytes — while both leaf formulas of this pipeline stay
domain-separated and unambiguous. ``lp_decode`` is provided so the property test can *prove* the
round-trip instead of asserting it by eye.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
from dataclasses import dataclass
from typing import Any, Final, Iterable, Mapping, Sequence

import rfc8785

from canon import hashing

HASH_SIZE: Final[int] = hashing.HASH_SIZE
MAX_LP_PAYLOAD: Final[int] = hashing.MAX_LP_PAYLOAD
ZERO32: Final[bytes] = b"\x00" * HASH_SIZE

SCHEME_S1: Final[str] = "s1"
SCHEME_S2: Final[str] = "s2"

FORMAT_LEGACY: Final[str] = "legacy"
FORMAT_V1: Final[str] = "v1"
FORMAT_V2: Final[str] = "v2"

#: Keys the S1 legacy leaf commits to (P01.3 step 1).
S1_LEGACY_KEYS: Final[tuple[str, ...]] = ("seq", "h", "r", "status")

#: Pre-condition keys whose divergence makes two batches incomparable (step 4).
PRECONDITION_KEYS: Final[tuple[str, ...]] = (
    "BatchID",
    "OrderingPolicy",
    "TreeAlgo",
    "ContextID",
)

#: Classifier outcomes.
SAME = "same"
UNKNOWN = "unknown"


# ---------------------------------------------------------------------------------------------
# Framing (P01.3 step 2): uint16_be length prefix
# ---------------------------------------------------------------------------------------------


def _as_bytes(value: bytes | bytearray | memoryview | str) -> bytes:
    if isinstance(value, bytes):
        return value
    if isinstance(value, (bytearray, memoryview)):
        return bytes(value)
    if isinstance(value, str):
        return value.encode("utf-8")
    raise TypeError(f"expected bytes or str, got {type(value).__name__}")


def lp_encode(payload: bytes | str) -> bytes:
    """``uint16_be(len(payload)) || payload``; more than 65535 bytes is a hard error."""
    data = _as_bytes(payload)
    if len(data) > MAX_LP_PAYLOAD:
        raise ValueError(f"LP payload is {len(data)} bytes, limit is {MAX_LP_PAYLOAD}")
    return len(data).to_bytes(2, "big") + data


def lp_decode(data: bytes | str, offset: int = 0) -> tuple[bytes, int]:
    """Decode one LP field at ``offset``; returns ``(payload, next_offset)``."""
    raw = _as_bytes(data)
    if offset < 0 or offset + 2 > len(raw):
        raise ValueError("truncated LP header")
    length = int.from_bytes(raw[offset : offset + 2], "big")
    start = offset + 2
    end = start + length
    if end > len(raw):
        raise ValueError(f"truncated LP payload: need {length} bytes, have {len(raw) - start}")
    return raw[start:end], end


def lp_fields(*payloads: bytes | str) -> bytes:
    """Concatenate several LP fields (the S2 v2 pre-image body)."""
    return b"".join(lp_encode(payload) for payload in payloads)


def lp_decode_fields(data: bytes | str, count: int) -> list[bytes]:
    """Decode exactly ``count`` LP fields and require that they consume the whole buffer."""
    fields: list[bytes] = []
    offset = 0
    raw = _as_bytes(data)
    for _ in range(count):
        payload, offset = lp_decode(raw, offset)
        fields.append(payload)
    if offset != len(raw):
        raise ValueError(f"{len(raw) - offset} trailing bytes after {count} LP fields")
    return fields


# ---------------------------------------------------------------------------------------------
# Canonical record + derived identifiers (P01.3 step 1)
# ---------------------------------------------------------------------------------------------


def _hex32(value: str | bytes) -> bytes:
    """Decode a 64-character hex string (or accept raw 32 bytes) into a 32-byte digest."""
    if isinstance(value, bytes):
        if len(value) != HASH_SIZE:
            raise ValueError(f"expected {HASH_SIZE} raw bytes, got {len(value)}")
        return value
    data = bytes.fromhex(value)
    if len(data) != HASH_SIZE:
        raise ValueError(f"expected 32 bytes of hex, got {len(data)}")
    return data


def canonical_record_bytes(record: Mapping[str, Any]) -> bytes:
    """``F_Pi(d)`` — the RFC 8785 JCS byte string of a record."""
    if not isinstance(record, Mapping):
        raise TypeError(f"record must be a mapping, got {type(record).__name__}")
    return rfc8785.dumps(dict(record))


def compute_pid(manifest: Mapping[str, Any]) -> bytes:
    """``pid = sha256(JCS(manifest))``; the manifest must not embed its own ``pid``."""
    if not isinstance(manifest, Mapping):
        raise TypeError(f"manifest must be a mapping, got {type(manifest).__name__}")
    payload = dict(manifest)
    if "pid" in payload:
        raise ValueError(
            "the manifest must not carry 'pid': the identifier is derived from the manifest, so an "
            "embedded pid could never be verified"
        )
    return hashlib.sha256(canonical_record_bytes(payload)).digest()


def compute_epid(manifest: Mapping[str, Any]) -> bytes:
    """S2 entity identifier — same construction as :func:`compute_pid`, over ``epid``."""
    if not isinstance(manifest, Mapping):
        raise TypeError(f"manifest must be a mapping, got {type(manifest).__name__}")
    payload = dict(manifest)
    if "epid" in payload:
        raise ValueError("the manifest must not carry 'epid'")
    return hashlib.sha256(canonical_record_bytes(payload)).digest()


# ---------------------------------------------------------------------------------------------
# S1 adapter: legacy leaves / v2 leaves / tree / chain
# ---------------------------------------------------------------------------------------------


def s1_leaf_legacy(
    seq: int,
    h: bytes | str,
    receipt_hash: bytes | str,
    status: bytes | str,
) -> bytes:
    """Legacy leaf over the four committed keys, canonicalised by JCS."""
    return hashing.leaf_legacy(seq, h, receipt_hash, status)


def s1_leaf_v2(pid_32: bytes | str, canonical_bytes: bytes | str) -> bytes:
    """v2 leaf: ``H(0x00 || 0x02 || pid_32 || F_Pi(d))``."""
    return hashing.leaf_v2(pid_32, canonical_bytes)


def s1_leaf_for_record(record: Mapping[str, Any], *, pid_32: bytes | str | None) -> bytes:
    """Choose the leaf formula from the presence of ``pid_32`` (legacy ⇔ no pid)."""
    if pid_32 is None:
        missing = [key for key in S1_LEGACY_KEYS if key not in record]
        if missing:
            raise ValueError(f"legacy record is missing {missing}")
        return s1_leaf_legacy(record["seq"], record["h"], record["r"], record["status"])
    return s1_leaf_v2(pid_32, canonical_record_bytes(record))


def merkle_root(leaves: Sequence[bytes]) -> bytes:
    """Binary Merkle root with domain-separated internal nodes.

    An odd node is promoted (carried up) unchanged; this is the only rule the campaign uses, and it
    is recorded in the report because a different odd-node rule is a classic drift source.
    """
    if not leaves:
        raise ValueError("cannot build a Merkle tree from zero leaves")
    level = [bytes(leaf) for leaf in leaves]
    for leaf in level:
        if len(leaf) != HASH_SIZE:
            raise ValueError(f"leaf must be {HASH_SIZE} bytes, got {len(leaf)}")
    while len(level) > 1:
        next_level: list[bytes] = [
            hashing.internal_node(level[index], level[index + 1])
            for index in range(0, len(level) - 1, 2)
        ]
        if len(level) % 2:
            next_level.append(level[-1])  # promote the odd node
        level = next_level
    return level[0]


def s1_batch_root(records: Sequence[Mapping[str, Any]], *, pid_32: bytes | str | None) -> bytes:
    """Merkle root of one S1 batch."""
    return merkle_root([s1_leaf_for_record(record, pid_32=pid_32) for record in records])


def s1_chain(
    batch_roots: Sequence[bytes],
    *,
    start_j: int = 0,
    genesis: bytes = ZERO32,
) -> list[bytes]:
    """Root chain ``r_j = H(0x02 || j || r_{j-1} || merkle_root(B_j))`` for consecutive batches."""
    chain: list[bytes] = []
    previous = bytes(genesis)
    for offset, merkle_root_bytes in enumerate(batch_roots):
        previous = hashing.root_chain(start_j + offset, previous, merkle_root_bytes)
        chain.append(previous)
    return chain



# ---------------------------------------------------------------------------------------------
# S2 adapter: v1 leaves / v2 LP leaves / nonce evolution
# ---------------------------------------------------------------------------------------------


def s2_leaf_v1(cred_id: bytes | str, status_nonce: bytes | str) -> bytes:
    """v1 status leaf: plain concatenation, no length framing."""
    return hashing.s2_leaf_v1(cred_id, status_nonce)


def s2_leaf_v2(epid_32: bytes | str, cred_id: bytes | str, status_nonce: bytes | str) -> bytes:
    """v2 status leaf: entity-pid + two length-prefixed fields."""
    return hashing.s2_leaf_v2(epid_32, cred_id, status_nonce)


def s2_pre_image_body(cred_id: bytes | str, status_nonce: bytes | str) -> bytes:
    """``LP(cred_id) || LP(status_nonce)`` — the framing the v2 leaf relies on."""
    return lp_fields(cred_id, status_nonce)


#: Status-code registry (protocol §2.S): the three enumerated codes.
STATUS_CODE_REGISTRY: Final[dict[str, int]] = {
    "REVOCATION": 0x01,
    "SUSPENSION": 0x02,
    "REINSTATEMENT": 0x03,
}

#: Accepted textual aliases (case-insensitive) → code byte.
STATUS_CODE_ALIASES: Final[dict[str, int]] = {
    "revoked": 0x01,
    "suspended": 0x02,
    "reinstated": 0x03,
}


def _status_code_bytes(status_code: int | bytes | str) -> bytes:
    """Encode a status code per the frozen registry (protocol §2.S).

    Accepted forms: ``int`` in ``0..255`` (the raw byte), a ``bytes``-like value of **exactly one**
    byte, or a case-insensitive alias of :data:`STATUS_CODE_ALIASES`. Anything else is a
    ``ValueError`` — an unknown status string must never be hashed as its own text.
    """
    if isinstance(status_code, bool):
        raise ValueError(f"status_code must not be a bool, got {status_code!r}")
    if isinstance(status_code, int):
        if not 0 <= status_code <= 0xFF:
            raise ValueError(f"integer status_code must fit one byte (0..255), got {status_code}")
        return bytes([status_code])
    if isinstance(status_code, (bytes, bytearray, memoryview)):
        data = bytes(status_code)
        if len(data) != 1:
            raise ValueError(f"bytes status_code must be exactly one byte, got {len(data)}")
        return data
    if isinstance(status_code, str):
        key = status_code.strip().lower()
        if key not in STATUS_CODE_ALIASES:
            raise ValueError(
                f"unknown status alias {status_code!r}; registry is {sorted(STATUS_CODE_ALIASES)}"
            )
        return bytes([STATUS_CODE_ALIASES[key]])
    raise ValueError(f"status_code must be int, bytes or str, got {type(status_code).__name__}")


def evolve_nonce(nonce: bytes | str, status_code: int | bytes | str) -> bytes:
    """``nonce_{k+1} = H(nonce_k || StatusCode)``."""
    return hashlib.sha256(_as_bytes(nonce) + _status_code_bytes(status_code)).digest()


def s2_nonce_chain(
    initial_nonce: bytes | str, status_codes: Iterable[int | bytes | str]
) -> list[bytes]:
    """Apply :func:`evolve_nonce` for each status code, returning every intermediate nonce."""
    nonces: list[bytes] = []
    current = _as_bytes(initial_nonce)
    for code in status_codes:
        current = evolve_nonce(current, code)
        nonces.append(current)
    return nonces



# ---------------------------------------------------------------------------------------------
# Verifier (P01.3 step 3): the format is chosen by ``j`` against ``E_cut``
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Verdict:
    """Outcome of one batch verification; ``reason`` is stable and machine-readable."""

    accepted: bool
    reason: str


PID_MISSING: Final[str] = "PidMissing"
PID_MISMATCH: Final[str] = "PidMismatch"
ROOT_MISMATCH: Final[str] = "RootMismatch"
SCHEME_UNKNOWN: Final[str] = "SchemeUnknown"
NO_RECORDS: Final[str] = "NoRecords"
VERIFIED: Final[str] = "Ok"


def expected_format(j: int, e_cut: int, *, scheme: str = SCHEME_S1) -> str:
    """``j < E_cut`` ⇒ legacy/v1, ``j >= E_cut`` ⇒ v2 (the cut-over is inclusive on the v2 side)."""
    if isinstance(j, bool) or not isinstance(j, int) or j < 0:
        raise ValueError(f"j must be a non-negative integer, got {j!r}")
    if isinstance(e_cut, bool) or not isinstance(e_cut, int) or e_cut < 0:
        raise ValueError(f"E_cut must be a non-negative integer, got {e_cut!r}")
    if scheme not in {SCHEME_S1, SCHEME_S2}:
        raise ValueError(f"unknown scheme {scheme!r}")
    if j < e_cut:
        return FORMAT_LEGACY if scheme == SCHEME_S1 else FORMAT_V1
    return FORMAT_V2


def verify_batch(
    *,
    j: int,
    batch_root: bytes | str,
    e_cut: int,
    scheme: str = SCHEME_S1,
    records: Sequence[Mapping[str, Any]] | None = None,
    credentials: Sequence[Mapping[str, Any]] | None = None,
    manifest: Mapping[str, Any] | None = None,
    claimed_pid: bytes | str | None = None,
) -> Verdict:
    """Verify one batch against ``E_cut`` and the manifest-derived identifier.

    * ``j < E_cut``: legacy (S1) / v1 (S2) — these batches carry **no** ``pid``/``epid``, so they
      are accepted without one (a supplied identifier is ignored).
    * ``j >= E_cut``: v2 — the identifier is recomputed from the manifest and must match
      ``claimed_pid``; a missing or different identifier is rejected.

    The root is always recomputed from the records (S1) or credentials (S2) and compared.
    """
    if scheme not in {SCHEME_S1, SCHEME_S2}:
        return Verdict(False, SCHEME_UNKNOWN)
    fmt = expected_format(j, e_cut, scheme=scheme)
    claimed = None if claimed_pid is None else _hex32(claimed_pid)

    if scheme == SCHEME_S1:
        if not records:
            return Verdict(False, NO_RECORDS)
        if fmt == FORMAT_V2:
            pid = compute_pid(manifest or {})
            if claimed is None:
                return Verdict(False, PID_MISSING)
            if claimed != pid:
                return Verdict(False, PID_MISMATCH)
            recomputed = s1_batch_root(records, pid_32=pid)
        else:
            recomputed = s1_batch_root(records, pid_32=None)
    else:
        if not credentials:
            return Verdict(False, NO_RECORDS)
        if fmt == FORMAT_V2:
            epid = compute_epid(manifest or {})
            if claimed is None:
                return Verdict(False, PID_MISSING)
            if claimed != epid:
                return Verdict(False, PID_MISMATCH)
            leaves = [s2_leaf_v2(epid, item["cred_id"], item["status_nonce"]) for item in credentials]
        else:
            leaves = [s2_leaf_v1(item["cred_id"], item["status_nonce"]) for item in credentials]
        recomputed = merkle_root(leaves)

    if recomputed != _hex32(batch_root):
        return Verdict(False, ROOT_MISMATCH)
    return Verdict(True, VERIFIED)


# ---------------------------------------------------------------------------------------------
# Pre-condition classifier (P01.3 step 4)
# ---------------------------------------------------------------------------------------------


def classify_preconditions(left: Mapping[str, Any], right: Mapping[str, Any]) -> str:
    """``same`` when BatchID/OrderingPolicy/TreeAlgo/ContextID agree, else ``unknown``.

    A shared hash of two batches that disagree on a pre-condition is not evidence of equality — it
    is evidence that the two runs are not comparable, which is exactly what ``unknown`` records.
    """
    for key in PRECONDITION_KEYS:
        if left.get(key) != right.get(key):
            return UNKNOWN
    return SAME


def differing_preconditions(left: Mapping[str, Any], right: Mapping[str, Any]) -> list[str]:
    """The pre-condition keys that differ (empty list ⇔ :data:`SAME`)."""
    return [key for key in PRECONDITION_KEYS if left.get(key) != right.get(key)]



# ---------------------------------------------------------------------------------------------
# Salt fixtures (P03): regime F1 (locked) / F2 (independent), wired into E_S
# ---------------------------------------------------------------------------------------------

SALT_FIXTURES_REL: Final[str] = "derived/salt_fixtures.json"
_DEFAULT_FIXTURES: Final[pathlib.Path] = (
    pathlib.Path(__file__).resolve().parents[2] / SALT_FIXTURES_REL
)


def load_salt_fixtures(path: pathlib.Path | str | None = None) -> dict[str, str]:
    """Return the flat ``{key: hex64}`` map of the frozen salt fixture (read-only artefact)."""
    fixture_path = pathlib.Path(path) if path is not None else _DEFAULT_FIXTURES
    document = json.loads(fixture_path.read_text(encoding="utf-8"))
    salts = document.get("salts", {})
    if len(salts) != 8:
        raise ValueError(f"{fixture_path}: expected 8 salts, found {len(salts)}")
    for key, value in salts.items():
        if not re.fullmatch(r"[0-9a-f]{64}", str(value)):
            raise ValueError(f"{fixture_path}: {key} is not lowercase hex64")
    return dict(salts)


def salt_pair(
    regime: str,
    implementation: str = "py",
    *,
    fixtures: Mapping[str, str] | None = None,
) -> tuple[bytes, bytes]:
    """Return ``(payer_salt, amount_salt)`` as raw bytes for a regime.

    ``F1`` (locked) uses one pair for every implementation; ``F2`` (independent) uses the pair of the
    named implementation, which is how three uncoordinated teams are modelled.
    """
    table = fixtures if fixtures is not None else load_salt_fixtures()
    key = regime.strip().lower()
    if key == "f1":
        prefix = "f1"
    elif key == "f2":
        prefix = f"f2.{implementation.strip().lower()}"
    else:
        raise ValueError(f"unknown salt regime {regime!r} (expected F1 or F2)")
    try:
        payer = bytes.fromhex(table[f"{prefix}.payer_salt"])
        amount = bytes.fromhex(table[f"{prefix}.amount_salt"])
    except KeyError as error:
        raise ValueError(f"salt fixture has no entry {error.args[0]!r}") from error
    return payer, amount


def encode_with_regime(
    typed: Mapping[str, Any],
    regime: str = "F1",
    implementation: str = "py",
    *,
    fixtures: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Encode a typed record with the salts of ``regime`` (F1 locked, F2 independent)."""
    from canon.transform import E_S  # local import: pipeline stays free of a hard dependency

    payer, amount = salt_pair(regime, implementation, fixtures=fixtures)
    return E_S(typed, payer_salt=payer, amount_salt=amount)


# ---------------------------------------------------------------------------------------------
# Golden-vector dispatcher (P01.3 step 4 / acceptance P1)
# ---------------------------------------------------------------------------------------------

#: The six vector types of ``vectors/golden_v1.json`` and the adapter behind each of them.
VECTOR_TYPES: Final[tuple[str, ...]] = (
    "leaf_legacy",
    "internal_node",
    "root_chain",
    "leaf_v2",
    "s2_leaf_v1",
    "s2_leaf_v2",
)


def compute_vector(vector: Mapping[str, Any]) -> bytes:
    """Recompute one golden vector through the adapters; returns the raw 32-byte digest.

    Encoding conventions are inherited from the frozen generator (``scripts/gen_golden_vectors.py``):
    the ``leaf_legacy`` and ``s2_*`` text fields are committed **as text** (the pilot encodes
    identifiers as hex strings), while the 32-byte digest fields are hex-decoded to raw bytes.
    """
    kind = vector["type"]
    data = vector["input"]
    if kind == "leaf_legacy":
        return s1_leaf_legacy(int(data["seq"]), data["h"], data["receipt_hash"], data["status"])
    if kind == "internal_node":
        return hashing.internal_node(_hex32(data["left"]), _hex32(data["right"]))
    if kind == "root_chain":
        return hashing.root_chain(
            int(data["j"]), _hex32(data["r_prev"]), _hex32(data["merkle_root"])
        )
    if kind == "leaf_v2":
        return s1_leaf_v2(_hex32(data["pid_32"]), bytes.fromhex(data["canonical_bytes"]))
    if kind == "s2_leaf_v1":
        return s2_leaf_v1(data["cred_id"], data["status_nonce"])
    if kind == "s2_leaf_v2":
        return s2_leaf_v2(_hex32(data["epid_32"]), data["cred_id"], data["status_nonce"])
    raise ValueError(f"unknown vector type {kind!r} (expected one of {VECTOR_TYPES})")


def vector_pre_image(vector: Mapping[str, Any]) -> bytes:
    """The pre-image of a vector — used by the tests to show *why* a vector holds."""
    kind = vector["type"]
    data = vector["input"]
    if kind == "leaf_legacy":
        return hashing.leaf_legacy_pre_image(
            int(data["seq"]), data["h"], data["receipt_hash"], data["status"]
        )
    if kind == "internal_node":
        return hashing.internal_node_pre_image(_hex32(data["left"]), _hex32(data["right"]))
    if kind == "root_chain":
        return hashing.root_chain_pre_image(
            int(data["j"]), _hex32(data["r_prev"]), _hex32(data["merkle_root"])
        )
    if kind == "leaf_v2":
        return hashing.leaf_v2_pre_image(
            _hex32(data["pid_32"]), bytes.fromhex(data["canonical_bytes"])
        )
    if kind == "s2_leaf_v1":
        return hashing.s2_leaf_v1_pre_image(data["cred_id"], data["status_nonce"])
    if kind == "s2_leaf_v2":
        return hashing.s2_leaf_v2_pre_image(
            _hex32(data["epid_32"]), data["cred_id"], data["status_nonce"]
        )
    raise ValueError(f"unknown vector type {kind!r}")

