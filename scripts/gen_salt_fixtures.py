"""P02.2 — salt fixtures F1 (locked) and F2 (independent), plus their verification.

Two regimes are frozen for the campaign:

``F1`` — **locked**: one salt pair shared by every implementation. This is the regime in which the
pipeline is expected to agree byte-for-byte, so it carries no salt-induced drift.

``F2`` — **independent**: each implementation (Python, JavaScript, Go) derives its own salt pair,
which models three teams that never coordinated their salt choice. This is the regime that produces
salt-induced divergence between otherwise conformant implementations.

Every salt is ``sha256(<pre-image>)`` rendered as lowercase hex64, and the pre-image is stored next to
it so the value is self-verifying: ``sha256(pre_image) == salt`` can be recomputed without trusting
this script. The freeze date is a **fixed constant** rather than the wall clock, so regenerating the
fixture is byte-identical (R4) — a frozen artefact whose bytes depend on when it was generated could
not be sealed meaningfully.

Usage::

    python scripts/gen_salt_fixtures.py            # write and verify derived/salt_fixtures.json
    python scripts/gen_salt_fixtures.py --check    # verify the existing file only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = 42
FREEZE_DATE = "2026-11-08"
OUT_REL = "derived/salt_fixtures.json"
HEX64 = re.compile(r"^[0-9a-f]{64}$")

#: F1 — one salt pair for every implementation.
F1_LABELS = {
    "payer_salt": "canon-drift/f1-payer-salt/v1",
    "amount_salt": "canon-drift/f1-amount-salt/v1",
}

#: F2 — one salt pair per implementation (independent regime).
F2_LABELS = {
    "py": {
        "payer_salt": "canon-drift/f2-py-payer-salt/v1",
        "amount_salt": "canon-drift/f2-py-amount-salt/v1",
    },
    "js": {
        "payer_salt": "canon-drift/f2-js-payer-salt/v1",
        "amount_salt": "canon-drift/f2-js-amount-salt/v1",
    },
    "go": {
        "payer_salt": "canon-drift/f2-go-payer-salt/v1",
        "amount_salt": "canon-drift/f2-go-amount-salt/v1",
    },
}


def salt(pre_image: str) -> str:
    """``sha256(pre_image)`` as lowercase hex64."""
    return hashlib.sha256(pre_image.encode("utf-8")).hexdigest()


def build() -> dict:
    pre_images: dict[str, str] = {}
    salts: dict[str, str] = {}

    for name, label in F1_LABELS.items():
        pre_images[f"f1.{name}"] = label
        salts[f"f1.{name}"] = salt(label)

    for implementation, labels in F2_LABELS.items():
        for name, label in labels.items():
            pre_images[f"f2.{implementation}.{name}"] = label
            salts[f"f2.{implementation}.{name}"] = salt(label)

    return {
        "task": "P02.2",
        "purpose": (
            "Salt fixtures for the two campaign regimes: F1 (locked, one salt pair for every "
            "implementation) and F2 (independent, one salt pair per implementation)."
        ),
        "seed": SEED,
        "freeze_date": FREEZE_DATE,
        "constructor": "salt = sha256(utf8(pre_image)) as lowercase hex64",
        "regimes": {
            "F1": {
                "mode": "locked",
                "description": "single salt pair shared by Python, JavaScript and Go",
                "salts": {name: salts[f"f1.{name}"] for name in F1_LABELS},
            },
            "F2": {
                "mode": "independent",
                "description": "per-implementation salt pair (three uncoordinated teams)",
                "implementations": {
                    implementation: {name: salts[f"f2.{implementation}.{name}"] for name in labels}
                    for implementation, labels in F2_LABELS.items()
                },
            },
        },
        "salts": dict(sorted(salts.items())),
        "pre_images": dict(sorted(pre_images.items())),
    }


def verify(document: dict) -> list[str]:
    """Return the list of problems found; empty means the fixture is sound."""
    problems: list[str] = []
    salts = document.get("salts", {})
    pre_images = document.get("pre_images", {})

    if len(salts) != 8:
        problems.append(f"expected exactly 8 salts, found {len(salts)}")
    if set(salts) != set(pre_images):
        problems.append("salts and pre_images do not cover the same keys")
    for key, value in salts.items():
        if not HEX64.match(str(value)):
            problems.append(f"{key}: not lowercase hex64 ({value!r})")
            continue
        expected = salt(pre_images.get(key, ""))
        if value != expected:
            problems.append(f"{key}: {value} != sha256(pre_image) = {expected}")
    if salts.get("f1.payer_salt") == salts.get("f1.amount_salt"):
        problems.append("F1 must use distinct payer and amount salts")
    for implementation in F2_LABELS:
        payer = salts.get(f"f2.{implementation}.payer_salt")
        amount = salts.get(f"f2.{implementation}.amount_salt")
        if payer == amount:
            problems.append(f"F2.{implementation}: payer and amount salts must differ")
    if document.get("seed") != SEED:
        problems.append(f"seed must be {SEED}, found {document.get('seed')!r}")
    if document.get("freeze_date") != FREEZE_DATE:
        problems.append(f"freeze_date must be {FREEZE_DATE}, found {document.get('freeze_date')!r}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="P02.2 salt fixtures (F1 locked, F2 independent)")
    parser.add_argument("--out", default=OUT_REL)
    parser.add_argument("--check", action="store_true", help="verify the existing file only")
    args = parser.parse_args(argv)

    path = REPO_ROOT / args.out
    if args.check:
        document = json.loads(path.read_text(encoding="utf-8"))
    else:
        document = build()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
        )

    problems = verify(document)
    for key, value in sorted(document["salts"].items()):
        print(f"{key:<24} {value}")
    print(f"salts: {len(document['salts'])}")
    if problems:
        print("RESULT: FAIL")
        for problem in problems:
            print("  " + problem)
        return 1
    print("RESULT: PASS" + (" (verified)" if args.check else f" (wrote {args.out})"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

