"""P05b — produce the double-blind variant of the manuscript.

The LNCS title page carries names, ORCIDs, affiliations, e-mails and a named funded project; a blind
submission must not. This script copies ``tex/manuscript.tex`` to ``tex/manuscript_anon.tex`` and makes
exactly the substitutions the Lead listed, then **verifies** that no identifying string survived and
that the document is still structurally sound.

Rules:

* author metadata is replaced, not deleted silently — LNCS still needs an ``\\author``/``\\institute``
  block to compile;
* the grant line becomes "an anonymized institutional grant";
* self-citations stay (LNCS allows them) — they are already third-person, so nothing is rewritten;
* the output is written with LF endings and its sha256 printed;
* ``--check`` reports what would change without writing.

Usage::

    python3 scripts/anonymize_manuscript.py            # writes tex/manuscript_anon.tex
    python3 scripts/anonymize_manuscript.py --check    # dry run
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = REPO_ROOT / "tex" / "manuscript.tex"
TARGET = REPO_ROOT / "tex" / "manuscript_anon.tex"

# Strings that must not survive in the blind version.
FORBIDDEN = (
    "Minh Tuan Le", "Dat Thanh Pham", "M. T. Le", "D. T. Pham", "Hoai Giang",
    "0009-0009-1408-5854", "0009-0002-8381-2954",
    "Hanoi Open University", "Phenikaa", "KOET", "lmtuan@", "dat.phamthanh1@",
    "MHN2026-CT01-03", "hou.edu.vn", "phenikaa-uni",
)

REPLACEMENTS = (
    (
        "\\author{Minh Tuan Le\\inst{1,2}\\orcidID{0009-0009-1408-5854} \\and\n"
        "Dat Thanh Pham\\inst{3}\\orcidID{0009-0002-8381-2954}}",
        "\\author{Anonymous Author(s)\\inst{1}}",
        "author block (names + ORCIDs)",
    ),
    (
        "\\authorrunning{M. T. Le and D. T. Pham}",
        "\\authorrunning{Anonymous Author(s)}",
        "running head",
    ),
    (
        "\\institute{Faculty of Electrical and Electronic Engineering, Hanoi Open University, Hanoi, "
        "Vietnam\\\\\n\\email{lmtuan@hou.edu.vn} \\and\nKOET Company Ltd., Hanoi, Vietnam \\and\n"
        "School of Computing, Phenikaa University, Hanoi, Vietnam\\\\\n"
        "\\email{dat.phamthanh1@phenikaa-uni.edu.vn}}",
        "\\institute{Anonymous Institution\\\\\n\\email{anonymous@example.org}}",
        "institute block (affiliations + e-mails)",
    ),
    (
        "Supported in part by Hanoi Open University under Project MHN2026-CT01-03.",
        "Supported by an anonymized institutional grant.",
        "funding statement",
    ),
)


def apply(text: str, *, check_only: bool) -> tuple:
    """Apply the replacements in memory; ``check_only`` only suppresses writing.

    The replacements must always run so that ``verify`` inspects the *would-be* output — otherwise a dry
    run would always report the identifying strings as still present.
    """
    applied, failures = [], []
    for anchor, replacement, label in REPLACEMENTS:
        found = text.count(anchor)
        if found != 1:
            failures.append(f"{found} match(es) for {label} (expected 1)")
            continue
        text = text.replace(anchor, replacement)
        applied.append(label)
    return text, applied, failures


def verify(text: str) -> list:
    """Return the identifying strings that survived (empty list means the variant is clean)."""
    return [item for item in FORBIDDEN if item in text]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Produce the double-blind manuscript variant (P05b)")
    parser.add_argument("--check", action="store_true", help="report only, write nothing")
    args = parser.parse_args(argv)

    if not SOURCE.exists():
        raise SystemExit(f"anonymize: missing {SOURCE}")
    original = SOURCE.read_text(encoding="utf-8")
    blind, applied, failures = apply(original, check_only=args.check)

    print(f"source: {SOURCE.name}  ({len(original)} chars)")
    for label in applied:
        print(f"  replaced: {label}")
    for failure in failures:
        print(f"  ! {failure}")

    surviving = verify(blind)
    if surviving:
        print(f"  ! identifying strings still present: {surviving}")

    if blind.count("{") - blind.count("}") != original.count("{") - original.count("}"):
        print("  ! brace balance changed")
        return 2
    if blind.count("\\begin{thebibliography}") != 1 or blind.count("\\end{document}") != 1:
        print("  ! document structure lost")
        return 2
    if failures or surviving:
        print("RESULT: FAIL — nothing written (STOP/S2)")
        return 1
    if args.check:
        print("RESULT: CHECK OK (nothing written)")
        return 0

    TARGET.write_text(blind, encoding="utf-8", newline="\n")
    print(f"wrote {TARGET.name}: sha256={hashlib.sha256(TARGET.read_bytes()).hexdigest()}")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())

