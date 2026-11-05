#!/usr/bin/env python3
"""Python leg of the cross-language JCS smoke test (P00.2 §5.1).

Reads a fixture holding a JSON array of documents, canonicalizes every element with
``rfc8785`` (the pinned 0.1.3 wheel in pins/artifacts/) and prints one canonical
serialization per line to stdout.

Bytes are written through ``sys.stdout.buffer`` so that Windows text-mode newline
translation can never alter the comparison against the JS/Go legs.

Usage:
    .venv/Scripts/python scripts/smoke_py.py scripts/fixtures/smoke_docs.json
"""

from __future__ import annotations

import json
import pathlib
import sys

import rfc8785


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: smoke_py.py <fixture.json>", file=sys.stderr)
        return 2

    docs = json.loads(pathlib.Path(argv[1]).read_text(encoding="utf-8"))
    if not isinstance(docs, list):
        print("smoke_py.py: fixture must be a JSON array", file=sys.stderr)
        return 2

    out = sys.stdout.buffer
    for doc in docs:
        out.write(rfc8785.dumps(doc))
        out.write(b"\n")
    out.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
