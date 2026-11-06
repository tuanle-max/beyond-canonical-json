"""P02.1 — corpus freeze: generate, classify and seal the 7900-pair corpus.

Reuses the P01-validated pipeline unchanged (``transform.T_S``/``E_S``, ``mutators``, the schema
validators and the Rust BOO oracle), so the corpus is a *measurement* of the frozen artefacts rather
than a re-implementation:

    raw event --T_S--> typed --E_S--> canonical --schema v1.1--> --BOO--> Eq/Neq/Abstain

Corpus composition (frozen in EXPERIMENT_PROTOCOL §3):

    K-12  700 bases x 7 mutators (Matrix A)          = 4900 pairs
    E9    300 bases x 10 mutators (Matrix A + B)     = 3000 pairs
    ------------------------------------------------------------
    Ngen                                             = 7900 pairs

Each pair is classified into exactly one funnel bucket (``reject`` / ``invalid`` / ``accepted``) and
every accepted pair carries the oracle verdict. The artefact stores, per pair, the classification
plus the RFC 8785 digest of both canonical records — enough to audit every equality claim while
keeping the sealed file small; the records themselves are reproducible from ``seed`` plus the pinned
code hashes recorded in the header.

Hard assertions (STOP S1/S2): the counters must match the frozen targets exactly and every one of the
five negative controls must be ``Neq``.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import random
import subprocess
import sys

import rfc8785

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "py"))

from canon.mutators import applicable_mutators, make_base_event, mutate  # noqa: E402
from canon.schema_validator import validate_e9, validate_k12  # noqa: E402
from canon.transform import E_S, T_S, Reject  # noqa: E402

SEED = 42
BASES = {"k12": 700, "e9": 300}
BOO_REL = "crates/boo/target/release/boo"
GOLDEN_SET_REL = "crates/boo/tests/golden_set.json"
CONTAINER = "p005"
CONTAINER_ROOT = "/repo"
BOO_TIMEOUT_SECONDS = 120

#: Frozen targets (EXPERIMENT_PROTOCOL §3, FROZEN v1.1).
EXPECTED = {
    "funnel": {"Ngen": 7900, "Nacc": 7750, "Nrej": 150, "Ninvalid": 0,
               "Neq": 7250, "Nneq": 0, "Nund": 500},
    "by_schema": {
        "k12": {"generated": 4900, "accepted": 4900, "reject": 0, "invalid": 0, "Eq": 4550, "Nund": 350},
        "e9": {"generated": 3000, "accepted": 2850, "reject": 150, "invalid": 0, "Eq": 2700, "Nund": 150},
    },
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: pathlib.Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_digest(record: dict) -> str:
    """RFC 8785 digest of a canonical record — the audit handle stored in the corpus."""
    return sha256_bytes(rfc8785.dumps(record))


def _run(cmd: list[str], *, cwd: pathlib.Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)


def _binary_runs(binary: pathlib.Path) -> bool:
    if not binary.exists():
        return False
    try:
        return _run([str(binary)]).returncode == 3
    except OSError:
        return False


def boo_batch(pairs: list[tuple[str, str, dict, dict]]) -> dict[str, tuple[str, str]]:
    """Run the oracle for every ``(pair_id, schema, record_a, record_b)``; returns id → verdict."""
    scratch = REPO_ROOT / "derived" / ".corpus_pairs"
    if scratch.exists():
        for stale in scratch.glob("*.json"):
            stale.unlink()
    scratch.mkdir(parents=True, exist_ok=True)
    for pair_id, schema, record_a, record_b in pairs:
        (scratch / f"{schema}_{pair_id}.json").write_text(
            json.dumps({"a": record_a, "b": record_b}), encoding="utf-8", newline="\n"
        )

    results: dict[str, tuple[str, str]] = {}
    binary = REPO_ROOT / BOO_REL
    if _binary_runs(binary):
        for pair_id, schema, _, _ in pairs:
            done = _run([str(binary), "check", "--schema", schema, "--pair",
                         str(scratch / f"{schema}_{pair_id}.json")])
            body = json.loads(done.stdout) if done.stdout.strip() else {}
            results[pair_id] = (body.get("verdict", f"ParseError{done.returncode}"), body.get("reason", ""))
        return results

    container_root = CONTAINER_ROOT
    script = (
        f"cd {container_root} && for f in derived/.corpus_pairs/*.json; do "
        'name="$(basename "$f" .json)"; schema="${name%%_*}"; printf "%s\\t" "$name"; '
        f'./{BOO_REL} check --schema "$schema" --pair "$f" || true; done'
    )
    done = _run(["docker", "exec", CONTAINER, "bash", "-c", script])
    if done.returncode != 0:
        raise SystemExit(f"boo batch failed: {done.stderr.strip()[:300]}")
    for line in done.stdout.splitlines():
        if "\t" not in line:
            continue
        name, _, payload = line.partition("\t")
        _schema, _, pair_id = name.partition("_")
        body = json.loads(payload) if payload.strip() else {}
        results[pair_id] = (body.get("verdict", "ParseError"), body.get("reason", ""))
    return results


def negative_controls() -> tuple[list[dict], list[tuple[str, str, dict, dict]]]:
    """The five §4 negative controls, read from the frozen golden set (read-only)."""
    document = json.loads((REPO_ROOT / GOLDEN_SET_REL).read_text(encoding="utf-8"))
    selected = [pair for pair in document["pairs"] if pair["id"].startswith("NC")]
    if len(selected) != 5:
        raise SystemExit(f"expected exactly 5 NC pairs in the golden set, found {len(selected)}")
    payloads = [(pair["id"], pair.get("schema", "k12"), pair["a"], pair["b"]) for pair in selected]
    return selected, payloads

def _build() -> dict:


    rng = random.Random(SEED)
    validators = {"k12": validate_k12, "e9": validate_e9}
    totals = collections.Counter(Ngen=0, Nacc=0, Nrej=0, Ninvalid=0, Neq=0, Nneq=0, Nund=0)
    by_schema: dict[str, collections.Counter] = {name: collections.Counter() for name in BASES}
    by_class: dict[str, collections.Counter] = collections.Counter()
    reject_reasons: collections.Counter[str] = collections.Counter()
    pairs: list[dict] = []
    to_oracle: list[tuple[str, str, dict, dict]] = []

    for schema, count in BASES.items():
        for base_index in range(count):
            base = make_base_event(base_index, schema, rng)
            for mutator in applicable_mutators(schema):
                totals["Ngen"] += 1
                by_schema[schema]["generated"] += 1
                by_class[f"{mutator}|generated"] += 1
                doc_a, doc_b, meta = mutate(mutator, base, rng, index=base_index)
                pair_id = f"{mutator}-{schema}-{base_index:04d}"

                try:
                    record_a = E_S(T_S(doc_a, schema=schema))
                    record_b = E_S(T_S(doc_b, schema=schema))
                except Reject as reject:
                    totals["Nrej"] += 1
                    by_schema[schema]["reject"] += 1
                    by_class[f"{mutator}|reject"] += 1
                    reject_reasons[f"{mutator}:{reject.reason}"] += 1
                    pairs.append({
                        "id": pair_id, "schema": schema, "mutator": mutator,
                        "class": meta["class"], "stage": "reject", "verdict": None,
                        "reason": reject.reason, "intended": meta["intended_verdict"],
                        "a_sha256": None, "b_sha256": None,
                    })
                    continue

                if not (validators[schema](record_a) and validators[schema](record_b)):
                    totals["Ninvalid"] += 1
                    by_schema[schema]["invalid"] += 1
                    by_class[f"{mutator}|invalid"] += 1
                    pairs.append({
                        "id": pair_id, "schema": schema, "mutator": mutator,
                        "class": meta["class"], "stage": "invalid", "verdict": None,
                        "reason": "SchemaInvalid", "intended": meta["intended_verdict"],
                        "a_sha256": None, "b_sha256": None,
                    })
                    continue

                totals["Nacc"] += 1
                by_schema[schema]["accepted"] += 1
                pairs.append({
                    "id": pair_id, "schema": schema, "mutator": mutator,
                    "class": meta["class"], "stage": "accepted", "verdict": None,
                    "reason": None, "intended": meta["intended_verdict"],
                    "a_sha256": canonical_digest(record_a), "b_sha256": canonical_digest(record_b),
                })
                to_oracle.append((pair_id, schema, record_a, record_b))

    # one oracle batch for the whole corpus + the negative controls
    control_pairs, control_payloads = negative_controls()
    verdicts = boo_batch(to_oracle + control_payloads)

    for pair in pairs:
        if pair["stage"] != "accepted":
            continue
        verdict, reason = verdicts[pair["id"]]
        pair["verdict"] = verdict
        pair["reason"] = reason
        if verdict == "Eq":
            totals["Neq"] += 1
            by_schema[pair["schema"]]["Eq"] += 1
            by_class[f"{pair['mutator']}|Eq"] += 1
        elif verdict == "Abstain":
            totals["Nund"] += 1
            by_schema[pair["schema"]]["Nund"] += 1
            by_class[f"{pair['mutator']}|Abstain"] += 1
        elif verdict == "Neq":
            totals["Nneq"] += 1
            by_schema[pair["schema"]]["Nneq"] += 1
            by_class[f"{pair['mutator']}|Neq"] += 1
        else:
            by_class[f"{pair['mutator']}|ParseError"] += 1

    controls = [
        {
            "id": pair["id"],
            "schema": pair.get("schema", "k12"),
            "verdict": verdicts[pair["id"]][0],
            "reason": verdicts[pair["id"]][1],
            "intended": "Neq",
        }
        for pair in control_pairs
    ]

    return dict(
        totals=totals,
        by_schema=by_schema,
        by_class=by_class,
        reject_reasons=reject_reasons,
        pairs=pairs,
        controls=controls,
    )




def _funnel_view(built: dict) -> dict:
    totals = built["totals"]
    return {
        "Ngen": totals["Ngen"],
        "Nacc": totals["Nacc"],
        "Nrej": totals["Nrej"],
        "Ninvalid": totals["Ninvalid"],
        "Neq": totals["Neq"],
        "Nneq": totals["Nneq"],
        "Nund": totals["Nund"],
    }


def _by_schema_view(built: dict) -> dict:
    view = {}
    for name, counter in built["by_schema"].items():
        view[name] = {
            "generated": counter["generated"],
            "accepted": counter["accepted"],
            "reject": counter["reject"],
            "invalid": counter["invalid"],
            "Eq": counter["Eq"],
            "Nund": counter["Nund"],
            "Nneq": counter["Nneq"],
        }
    return view


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="P02.1 corpus freeze (7900 pairs, seed 42)")
    parser.add_argument("--out", default="derived/corpus_v1.1.json")
    args = parser.parse_args(argv)

    built = _build()
    funnel = _funnel_view(built)
    per_schema = _by_schema_view(built)
    controls = built["controls"]

    # ---- STOP S1: the funnel must match the frozen targets cell by cell -------------------------
    mismatches: list[str] = []
    for key, expected in EXPECTED["funnel"].items():
        if funnel[key] != expected:
            mismatches.append(f"funnel {key}: {funnel[key]} != {expected}")
    for schema, expected in EXPECTED["by_schema"].items():
        for key, value in expected.items():
            if per_schema[schema][key] != value:
                mismatches.append(f"{schema} {key}: {per_schema[schema][key]} != {value}")
    identity_one = funnel["Ngen"] == funnel["Nacc"] + funnel["Nrej"] + funnel["Ninvalid"]
    identity_two = funnel["Nacc"] == funnel["Neq"] + funnel["Nneq"] + funnel["Nund"]
    if not identity_one:
        mismatches.append("identity Ngen = Nacc + Nrej + Ninvalid failed")
    if not identity_two:
        mismatches.append("identity Nacc = Neq + Nneq + Nund failed")

    # ---- STOP S2: every negative control must be Neq -------------------------------------------
    bad_controls = [c for c in controls if c["verdict"] != "Neq"]

    document = {
        "task": "P02.1",
        "seed": SEED,
        "bases": dict(BASES),
        "protocol": "EXPERIMENT_PROTOCOL §2/§3 FROZEN v1.1",
        "pinned": {
            "schema_k12_core_sha256": file_sha256(REPO_ROOT / "schema" / "k12_core.json"),
            "schema_e9_extended_sha256": file_sha256(REPO_ROOT / "schema" / "e9_extended.json"),
            "transform_py_sha256": file_sha256(REPO_ROOT / "py" / "canon" / "transform.py"),
            "mutators_py_sha256": file_sha256(REPO_ROOT / "py" / "canon" / "mutators.py"),
            "boo_release_sha256": file_sha256(REPO_ROOT / BOO_REL)
            if (REPO_ROOT / BOO_REL).exists() else "<missing>",
        },
        "funnel": funnel,
        "identities": {
            "Ngen = Nacc + Nrej + Ninvalid": identity_one,
            "Nacc = Neq + Nneq + Nund": identity_two,
        },
        "expected": EXPECTED,
        "matches_expected": not mismatches,
        "mismatches": mismatches,
        "by_schema": per_schema,
        "by_class": {key: value for key, value in sorted(built["by_class"].items())},
        "reject_reasons": dict(sorted(built["reject_reasons"].items())),
        "negative_controls": controls,
        "negative_controls_all_neq": not bad_controls,
        "pair_count": len(built["pairs"]),
        "pairs": built["pairs"],
    }

    out_path = REPO_ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )

    print("funnel:", json.dumps(funnel, sort_keys=True))
    print("by_schema:", json.dumps(per_schema, sort_keys=True))
    print("controls:", json.dumps([(c["id"], c["verdict"]) for c in controls]))
    print(f"pairs written: {len(built['pairs'])}")
    print(f"wrote {args.out}")

    if mismatches:
        print("STOP S1 — funnel mismatch:")
        for line in mismatches:
            print("  " + line)
        return 1
    if bad_controls:
        print("STOP S2 — negative control did not return Neq:", json.dumps(bad_controls))
        return 1
    print("RESULT: PASS (funnel matches the frozen targets, all 5 NC Neq)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
