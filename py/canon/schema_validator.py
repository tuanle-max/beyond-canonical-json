"""JSON Schema validation for the canon-drift canonical evidence schemas (P00.3).

The schemas live in ``schema/`` (draft-07) and describe the two record shapes used by the
campaign:

* ``k12_core.json``  — K-12 core record, 10 properties (7 evidence fields + 2 field-level
  commitments ``h_payer`` / ``h_amount`` + the ingestion authentication tag);
* ``e9_extended.json`` — the same record plus the six domain fields of the secondary-domain
  workload, 16 properties in total.

Public API
----------
``validate_k12(record) -> bool`` / ``validate_e9(record) -> bool``
    ``True`` when the record satisfies the corresponding schema.

CLI
---
    python -m canon.schema_validator --schema k12 --file <path> [--csv <out.csv>] [--quiet]

``<path>`` holds a JSON array of records (or an object with a ``records`` array). The command
prints ``"<n>/<n> valid"`` on stdout and exits 0 when every record validates, 1 otherwise.

Validation uses ``jsonschema.validate`` (per the task spec) for the boolean helpers and
``Draft7Validator`` for the per-record error messages used by the CSV report. ``format``
assertions (``date-time``) are enforced through ``FormatChecker``.
"""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
from typing import Any, Iterable

from jsonschema import Draft7Validator, FormatChecker, ValidationError, validate

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA_DIR = REPO_ROOT / "schema"
SCHEMA_PATHS = {
    "k12": SCHEMA_DIR / "k12_core.json",
    "e9": SCHEMA_DIR / "e9_extended.json",
}

_FORMAT_CHECKER = FormatChecker()
_SCHEMA_CACHE: dict[str, dict[str, Any]] = {}


def schema_kinds() -> list[str]:
    """Sorted list of accepted ``--schema`` values."""
    return sorted(SCHEMA_PATHS)


def load_schema(kind: str) -> dict[str, Any]:
    """Return the parsed JSON Schema for ``kind`` (``"k12"`` or ``"e9"``)."""
    if kind not in SCHEMA_PATHS:
        raise ValueError(f"unknown schema kind: {kind!r} (expected one of {schema_kinds()})")
    if kind not in _SCHEMA_CACHE:
        _SCHEMA_CACHE[kind] = json.loads(SCHEMA_PATHS[kind].read_text(encoding="utf-8"))
    return _SCHEMA_CACHE[kind]


def validate_record(kind: str, record: dict[str, Any]) -> bool:
    """Validate one record against ``kind`` using ``jsonschema.validate``."""
    try:
        validate(instance=record, schema=load_schema(kind), format_checker=_FORMAT_CHECKER)
    except ValidationError:
        return False
    return True


def validate_k12(record: dict[str, Any]) -> bool:
    """True when ``record`` satisfies ``schema/k12_core.json``."""
    return validate_record("k12", record)


def validate_e9(record: dict[str, Any]) -> bool:
    """True when ``record`` satisfies ``schema/e9_extended.json``."""
    return validate_record("e9", record)


def record_errors(kind: str, record: dict[str, Any]) -> list[str]:
    """Return human-readable validation errors (empty list when the record is valid)."""
    validator = Draft7Validator(load_schema(kind), format_checker=_FORMAT_CHECKER)
    errors = sorted(validator.iter_errors(record), key=lambda e: (list(e.absolute_path), e.message))
    messages: list[str] = []
    for error in errors:
        location = "/".join(str(part) for part in error.absolute_path) or "<root>"
        messages.append(f"{location}: {error.message}")
    return messages


def load_records(path: pathlib.Path) -> list[dict[str, Any]]:
    """Load a JSON array of records (or an object carrying ``records``)."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        payload = payload.get("records", payload)
    if isinstance(payload, dict):
        payload = [payload]
    if not isinstance(payload, list):
        raise SystemExit(f"{path}: expected a JSON array of records")
    records: list[dict[str, Any]] = []
    for index, item in enumerate(payload, start=1):
        if not isinstance(item, dict):
            raise SystemExit(f"{path}: record #{index} is not a JSON object")
        records.append(item)
    return records


def record_id(record: dict[str, Any], index: int) -> str:
    """Stable identifier for the CSV report (idempotency key when present)."""
    value = record.get("idem_key")
    return value if isinstance(value, str) and value else f"record-{index:03d}"


def write_csv(path: pathlib.Path, rows: Iterable[tuple[str, bool, str]]) -> None:
    """Write the per-record validation table."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["record_id", "valid", "error_message"])
        for rid, ok, message in rows:
            writer.writerow([rid, "true" if ok else "false", message])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m canon.schema_validator",
        description="Validate canonical evidence records against the K-12 or E9 JSON Schema.",
    )
    parser.add_argument("--schema", required=True, choices=schema_kinds())
    parser.add_argument("--file", required=True, help="JSON file holding an array of records")
    parser.add_argument("--csv", help="optional path for a per-record CSV report")
    parser.add_argument("--quiet", action="store_true", help="print only the summary line")
    args = parser.parse_args(argv)

    source = pathlib.Path(args.file)
    if not source.is_file():
        print(f"schema_validator: no such file: {source}", file=sys.stderr)
        return 2

    records = load_records(source)
    rows: list[tuple[str, bool, str]] = []
    for index, record in enumerate(records, start=1):
        messages = record_errors(args.schema, record)
        rows.append((record_id(record, index), not messages, " | ".join(messages)))

    if args.csv:
        write_csv(pathlib.Path(args.csv), rows)

    invalid = [row for row in rows if not row[1]]
    if invalid and not args.quiet:
        for rid, _, message in invalid[:10]:
            print(f"INVALID {rid}: {message}", file=sys.stderr)
        if len(invalid) > 10:
            print(f"... {len(invalid) - 10} more invalid records", file=sys.stderr)

    total = len(rows)
    print(f"{total - len(invalid)}/{total} valid")
    return 0 if not invalid else 1


if __name__ == "__main__":
    raise SystemExit(main())

