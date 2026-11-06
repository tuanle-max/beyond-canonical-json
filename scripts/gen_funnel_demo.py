"""Corpus-funnel demo (P01.2 §3).

Generates 700 K-12 + 300 E9 base events (seed 42), pushes every applicable mutator pair through

    raw event --T_S--> typed --E_S--> canonical --BOO--> verdict

and writes ``derived/funnel_demo.json`` with the funnel counters:

    Ngen      pairs generated            = 7*700 + 10*300 = 7900
    Nrej      T_S rejected one side      (M10 ambiguity)
    Ninvalid  schema-invalid after E_S   (M3: null vs absent is a schema violation)
    Nacc      accepted ⇒ Neq + Nneq + Nund
    Neq       the oracle says "equal"
    Nneq      the oracle says "not equal"  (drift that canonicalisation did not absorb)
    Nund      the oracle abstains (INSUFFICIENT_METADATA, M8 without unit)

Identities asserted: ``Ngen == Nacc + Nrej + Ninvalid`` and ``Nacc == Neq + Nneq + Nund``.

Every text file is written with ``newline="\\n"`` on purpose (lesson D5: the Windows default would
make the artefact hash OS-dependent).
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import random
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "py"))

from canon.mutators import applicable_mutators, make_base_event, mutate  # noqa: E402
from canon.schema_validator import validate_e9, validate_k12  # noqa: E402
from canon.transform import E_S, T_S, Reject  # noqa: E402

SEED = 42
BASES = {"k12": 700, "e9": 300}
EXPECTED_NGEN = 7 * BASES["k12"] + 10 * BASES["e9"]  # 7900
BOO_TIMEOUT_SECONDS = 60


def write_json(path: pathlib.Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )


def find_boo(explicit: str | None) -> str:
    if explicit:
        return explicit
    env = os.environ.get("BOO_BIN")
    if env:
        return env
    for relative in ("crates/boo/target/release/boo", "crates/boo/target/debug/boo"):
        candidate = REPO_ROOT / relative
        if candidate.exists():
            return str(candidate)
    raise SystemExit("no boo binary: pass --boo or set BOO_BIN (see TASK_REPORT_P01_2.md)")


def run_boo(binary: str, schema: str, pair_path: pathlib.Path) -> tuple[str, str]:
    completed = subprocess.run(
        [binary, "check", "--schema", schema, "--pair", str(pair_path)],
        capture_output=True,
        text=True,
        timeout=BOO_TIMEOUT_SECONDS,
    )
    payload = json.loads(completed.stdout) if completed.stdout.strip() else {}
    return payload.get("verdict", f"ParseError{completed.returncode}"), payload.get("reason", "")


def new_bucket() -> dict[str, int]:
    return collections.Counter(
        generated=0, reject=0, invalid=0, accepted=0, Eq=0, Neq=0, Abstain=0, parse_error=0
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="P01.2 corpus-funnel demo")
    parser.add_argument("--boo", default=None, help="path to the `boo` CLI (default: BOO_BIN)")
    parser.add_argument("--out", default="derived/funnel_demo.json")
    parser.add_argument("--pair-dir", default="derived/.funnel_pairs")
    args = parser.parse_args(argv)

    binary = find_boo(args.boo)
    out_path = REPO_ROOT / args.out
    pair_dir = REPO_ROOT / args.pair_dir
    pair_dir.mkdir(parents=True, exist_ok=True)
    pair_path = pair_dir / "pair.json"

    rng = random.Random(SEED)
    totals: collections.Counter[str] = collections.Counter(
        Ngen=0, Nacc=0, Nrej=0, Ninvalid=0, Neq=0, Nneq=0, Nund=0
    )
    mutator_names = applicable_mutators("e9")
    by_class: dict[str, dict[str, int]] = {name: new_bucket() for name in mutator_names}
    by_schema: dict[str, dict[str, int]] = {"k12": new_bucket(), "e9": new_bucket()}
    reject_reasons: collections.Counter[str] = collections.Counter()
    invalid_examples: list[str] = []
    verdict_mismatches: list[str] = []

    for schema, count in BASES.items():
        validator = {"k12": validate_k12, "e9": validate_e9}[schema]
        for base_index in range(count):
            base = make_base_event(base_index, schema, rng)
            # CR-0009 / schema v1.1: `metadata.schema_version` is now an enum {k12_core, e9_extended}
            # while make_base_event still stamps the legacy "1.0" (mutators.py is outside this task's
            # allow-list). The funnel normalises it here; P02.1 should move this into the single
            # base-event factory so both paths agree.
            base["metadata"]["schema_version"] = "k12_core" if schema == "k12" else "e9_extended"
            for mutator in applicable_mutators(schema):
                totals["Ngen"] += 1
                by_class[mutator]["generated"] += 1
                by_schema[schema]["generated"] += 1
                doc_a, doc_b, meta = mutate(mutator, base, rng, index=base_index)

                try:
                    record_a = E_S(T_S(doc_a, schema=schema))
                    record_b = E_S(T_S(doc_b, schema=schema))
                except Reject as reject:
                    totals["Nrej"] += 1
                    by_class[mutator]["reject"] += 1
                    by_schema[schema]["reject"] += 1
                    reject_reasons[f"{mutator}:{reject.reason}"] += 1
                    continue

                if not (validator(record_a) and validator(record_b)):
                    totals["Ninvalid"] += 1
                    by_class[mutator]["invalid"] += 1
                    by_schema[schema]["invalid"] += 1
                    if len(invalid_examples) < 5:
                        invalid_examples.append(f"{mutator}/{schema}/{base_index}")
                    continue

                pair_path.write_text(
                    json.dumps({"a": record_a, "b": record_b}), encoding="utf-8", newline="\n"
                )
                verdict, reason = run_boo(binary, schema, pair_path)
                totals["Nacc"] += 1
                by_class[mutator]["accepted"] += 1
                by_schema[schema]["accepted"] += 1
                if verdict == "Eq":
                    totals["Neq"] += 1
                    by_class[mutator]["Eq"] += 1
                    by_schema[schema]["Eq"] += 1
                elif verdict == "Abstain":
                    totals["Nund"] += 1
                    by_class[mutator]["Abstain"] += 1
                    by_schema[schema]["Abstain"] += 1
                elif verdict == "Neq":
                    totals["Nneq"] += 1
                    by_class[mutator]["Neq"] += 1
                    by_schema[schema]["Neq"] += 1
                else:
                    by_class[mutator]["parse_error"] += 1
                if verdict != meta["intended_verdict"] and len(verdict_mismatches) < 20:
                    verdict_mismatches.append(
                        f"{mutator}/{schema}/{base_index}: intended={meta['intended_verdict']} "
                        f"boo={verdict} ({reason})"
                    )

    summary = {
        "task": "P01.2",
        "seed": SEED,
        "bases": dict(BASES),
        "boo_binary": str(binary),
        "funnel": {
            "Ngen": totals["Ngen"],
            "Nacc": totals["Nacc"],
            "Nrej": totals["Nrej"],
            "Ninvalid": totals["Ninvalid"],
            "Neq": totals["Neq"],
            "Nneq": totals["Nneq"],
            "Nund": totals["Nund"],
        },
        "identities": {
            "Ngen = Nacc + Nrej + Ninvalid": totals["Ngen"]
            == totals["Nacc"] + totals["Nrej"] + totals["Ninvalid"],
            "Nacc = Neq + Nneq + Nund": totals["Nacc"]
            == totals["Neq"] + totals["Nneq"] + totals["Nund"],
            "Ngen == 7900": totals["Ngen"] == EXPECTED_NGEN,
        },
        "by_class": {name: dict(bucket) for name, bucket in sorted(by_class.items())},
        "by_schema": {name: dict(bucket) for name, bucket in sorted(by_schema.items())},
        "reject_reasons": dict(sorted(reject_reasons.items())),
        "invalid_examples": invalid_examples,
        "verdict_mismatches": verdict_mismatches,
    }

    assert summary["identities"]["Ngen = Nacc + Nrej + Ninvalid"], summary["funnel"]
    assert summary["identities"]["Nacc = Neq + Nneq + Nund"], summary["funnel"]
    assert summary["identities"]["Ngen == 7900"], summary["funnel"]
    assert totals["Nrej"] > 0, "M10 must produce reject cases"
    assert totals["Nund"] > 0, "M8 must produce abstentions"

    write_json(out_path, summary)
    print("funnel:", json.dumps(summary["funnel"], sort_keys=True))
    print("identities:", json.dumps(summary["identities"], sort_keys=True))
    print("reject_reasons:", json.dumps(summary["reject_reasons"], sort_keys=True))
    print("by_schema:", json.dumps(summary["by_schema"], sort_keys=True))
    if verdict_mismatches:
        print("verdict_mismatches:", json.dumps(verdict_mismatches[:10]))
    print(f"wrote {out_path.relative_to(REPO_ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

