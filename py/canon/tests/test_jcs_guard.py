"""JCS conformance + source-hygiene guard tests for the ``canon`` package (P00.2 §6.1).

These tests pin the behaviour the experiment relies on:

* numbers are serialized with ECMAScript ``Number::toString`` semantics, not Python ``repr``
  (``1000.0`` → ``1000``, ``1e3`` → ``1000``, ``1e21`` → ``1e+21``);
* object keys are sorted and array order is preserved;
* strings use the minimal, lowercase ``\\uXXXX`` escaping of RFC 8785 and NFC text is emitted as
  raw UTF-8 rather than escaped;
* empty containers stay empty.

The last two tests are the **guard**: no module of the campaign may serialize JSON with
``json.dumps`` (Python's formatting is not JCS-compatible), so the source tree is scanned and any
occurrence outside ``py/canon/tests/`` fails the build.
"""

from __future__ import annotations

import json
import pathlib
import unicodedata

import pytest
import rfc8785

# py/canon — the package under test (this file lives in py/canon/tests/).
CANON_DIR = pathlib.Path(__file__).resolve().parents[1]
FORBIDDEN_TOKEN = "json.dumps("


def find_json_dumps_violations(root: pathlib.Path) -> list[str]:
    """Return ``path:line: source`` for every ``json.dumps(`` outside a ``tests`` directory."""
    violations: list[str] = []
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root)
        if "tests" in relative.parts:
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if FORBIDDEN_TOKEN in line:
                violations.append(f"{relative.as_posix()}:{lineno}: {line.strip()}")
    return violations


# ---------------------------------------------------------------- (a) key ordering


def test_key_ordering_is_sorted_and_utf16_based() -> None:
    """Keys are emitted in sorted order regardless of insertion order."""
    assert rfc8785.dumps({"b": 1, "a": 2}) == b'{"a":2,"b":1}'
    # "a" (U+0061) sorts before "€" (U+20AC): ordering is by key, never by insertion.
    assert rfc8785.dumps({"€": 1, "a": 2}) == b'{"a":2,"\xe2\x82\xac":1}'


# ---------------------------------------------------------------- (b) / (c) / (d) numbers


def test_float_1000_dot_0_serializes_as_1000() -> None:
    """1000.0 must not carry a fractional part (ECMAScript Number::toString)."""
    assert rfc8785.dumps(1000.0) == b"1000"


def test_exponent_1e3_serializes_as_1000() -> None:
    """1e3 is the same IEEE-754 value as 1000.0 and must serialize identically."""
    assert rfc8785.dumps(1e3) == b"1000"
    assert rfc8785.dumps(1e3) == rfc8785.dumps(1000.0)


def test_1e21_uses_ecmascript_exponent_form() -> None:
    """Threshold case: 1e21 flips to exponential notation as ``1e+21`` (not ``1e21``)."""
    assert rfc8785.dumps(1e21) == b"1e+21"


@pytest.mark.parametrize(
    ("value", "expected"),
    [(0.5, b"0.5"), (-2.25, b"-2.25"), (9007199254740991, b"9007199254740991")],
)
def test_safe_numbers_keep_canonical_form(value: float, expected: bytes) -> None:
    """Representative safe numbers (|v| < 2^53) round-trip to their canonical text."""
    assert rfc8785.dumps(value) == expected



# ---------------------------------------------------------------- (e) string escapes


def test_string_escapes_are_minimal_and_lowercase() -> None:
    """Quotes/backslashes use two-character escapes; control chars use lowercase \\u00XX."""
    serialized = rfc8785.dumps({"s": 'a"b\\c\nd\te\u0001f'})
    assert serialized == b'{"s":"a\\"b\\\\c\\nd\\te\\u0001f"}'
    assert b"\\u0001" in serialized          # lowercase hex, 4 digits
    assert b"\\u000A" not in serialized      # newline uses the 2-char escape, not \\u form
    assert b"\\u000D" not in serialized


def test_empty_object_and_array() -> None:
    """Empty containers serialize to ``{}`` / ``[]`` with no whitespace."""
    assert rfc8785.dumps({}) == b"{}"
    assert rfc8785.dumps([]) == b"[]"
    assert rfc8785.dumps({"o": {}, "a": []}) == b'{"a":[],"o":{}}'


# ---------------------------------------------------------------- (f) unicode NFC


def test_unicode_nfc_is_preserved_as_raw_utf8() -> None:
    """NFC text must be emitted as raw UTF-8, never \\u-escaped, and stay NFC."""
    precomposed = "éàüñÇ日本語😀"
    assert unicodedata.is_normalized("NFC", precomposed)

    serialized = rfc8785.dumps({"k": precomposed})
    expected = (
        b'{"k":"\xc3\xa9\xc3\xa0\xc3\xbc\xc3\xb1\xc3\x87'
        b'\xe6\x97\xa5\xe6\x9c\xac\xe8\xaa\x9e\xf0\x9f\x98\x80"}'
    )
    assert serialized == expected
    assert b"\\u00e9" not in serialized
    assert unicodedata.is_normalized("NFC", json.loads(serialized.decode("utf-8"))["k"])


# ---------------------------------------------------------------- arrays / nesting


def test_array_order_and_nesting_are_preserved() -> None:
    """Arrays are order-preserving; only object members are sorted, recursively."""
    doc = {"b": [3, {"z": 1, "a": 2}, [1, 2]], "a": {"y": [2, 1], "x": {}}}
    assert rfc8785.dumps(doc) == b'{"a":{"x":{},"y":[2,1]},"b":[3,{"a":2,"z":1},[1,2]]}'


# ---------------------------------------------------------------- (h) guard


def test_python_sources_never_use_json_dumps() -> None:
    """GUARD: no campaign module may serialize JSON via ``json.dumps`` (non-JCS output)."""
    violations = find_json_dumps_violations(CANON_DIR)
    assert violations == [], (
        "json.dumps( found in canon sources — use rfc8785.dumps instead:\n"
        + "\n".join(violations)
    )


def test_guard_detects_a_planted_violation(tmp_path: pathlib.Path) -> None:
    """The guard must not be vacuous: a planted violation is reported, tests/ is skipped."""
    planted = tmp_path / "planted.py"
    planted.write_text("import json\n\nblob = json.dumps({'a': 1})\n", encoding="utf-8")

    violations = find_json_dumps_violations(tmp_path)
    assert len(violations) == 1
    assert violations[0].startswith("planted.py:3:")

    ignored = tmp_path / "tests"
    ignored.mkdir()
    (ignored / "test_ok.py").write_text("x = json.dumps(1)\n", encoding="utf-8")
    assert find_json_dumps_violations(tmp_path) == violations[:1]
