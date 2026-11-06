"""P03 — experiment orchestrator (E1 conformance, E2 salt drift; E3/E4 blocked, see the report).

The script is designed to run **inside the Linux container** (the Rust oracle is a Linux binary):

    python3 scripts/run_experiments.py --only selftest,e1,e2

What each stage measures, and why the others are absent:

``selftest``  the P03 salt wiring. Under **F1** (locked) two implementations commit the same event to
              the same bytes; under **F2** (independent) they commit to different bytes. The oracle
              then answers ``Eq`` for F1 and ``Neq { Field h_payer }`` for F2 — which is the *specified*
              behaviour (§6: a mandatory field that differs is a Neq), not a bug.
``E1``        conformance: 200/200 frozen golden vectors and the 20-document Python/JavaScript/Go
              differential. (The "robustness corpus" named in the P03 prompt does not exist in the
              repository, so only the conformance half can be executed.)
``E2``        salt drift over the sealed corpus: run A with F1 and run B with F2, reporting raw counts
              plus the empirical flip rate (pairs whose verdict moves from Eq to Neq once the salts
              stop agreeing). SDR/UCR/SiDR/Cov are deliberately NOT emitted: they are defined in
              protocol §5, which is still ``TO FREEZE`` — inventing them would be design, not
              measurement.

``E3`` (multi-label classifier), ``E3b`` (omission look-alikes), ``E4`` (baselines B0-B3 with
Clopper-Pearson bounds) and ``E5`` are not implemented: the first two need a classifier that does not
exist anywhere in the repository, E4 needs the baseline definitions of protocol §6 (still
``TO FREEZE``) and E5 is not defined in the prompt at all. See ``TASK_REPORT_P03.md``.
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

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "py"))

from canon import pipeline, transform  # noqa: E402
from canon.mutators import applicable_mutators, make_base_event, mutate  # noqa: E402
from canon.schema_validator import validate_e9, validate_k12  # noqa: E402
from canon.transform import Reject  # noqa: E402

SEED = 42
BASES = {"k12": 700, "e9": 300}
BOO_REL = "crates/boo/target/release/boo"
CONTAINER = "p005"
CONTAINER_ROOT = "/repo"
OUT_DIR_REL = "derived/results"
GOLDEN_REL = "vectors/golden_v1.json"
SMOKE_FIXTURE_REL = "scripts/fixtures/smoke_docs.json"


def write_json(name: str, payload: object) -> pathlib.Path:
    path = REPO_ROOT / OUT_DIR_REL / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"wrote {OUT_DIR_REL}/{name}")
    return path


def file_sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run(cmd: list[str], *, cwd: pathlib.Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)


def _binary_runs(binary: pathlib.Path) -> bool:
    if not binary.exists():
        return False
    try:
        return _run([str(binary)]).returncode == 3
    except OSError:
        return False


def boo_verdicts(pairs: list[tuple[str, str, dict, dict]]) -> dict[str, tuple[str, str]]:
    """Oracle verdicts for ``(id, schema, record_a, record_b)``; native binary or the container."""
    scratch = REPO_ROOT / "derived" / ".p03_pairs"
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
            results[pair_id] = (body.get("verdict", f"ParseError{done.returncode}"),
                                body.get("reason", ""))
        return results

    script = (
        f"cd {CONTAINER_ROOT} && for f in derived/.p03_pairs/*.json; do "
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


# ---------------------------------------------------------------------------------------------
# selftest — P03 salt wiring (F1 identical, F2 divergent, oracle verdicts checked)
# ---------------------------------------------------------------------------------------------


def stage_selftest(fixtures: dict[str, str]) -> dict:
    rng = random.Random(SEED)
    base = make_base_event(1, "k12", rng)
    typed = transform.T_S(base)

    f1_py = pipeline.encode_with_regime(typed, "F1", "py", fixtures=fixtures)
    f1_js = pipeline.encode_with_regime(typed, "F1", "js", fixtures=fixtures)
    f2_py = pipeline.encode_with_regime(typed, "F2", "py", fixtures=fixtures)
    f2_js = pipeline.encode_with_regime(typed, "F2", "js", fixtures=fixtures)
    default = transform.E_S(typed)  # S0 default must be untouched by the wiring

    verdicts = boo_verdicts([
        ("SELFTEST-F1", "k12", f1_py, f1_js),
        ("SELFTEST-F2", "k12", f2_py, f2_js),
    ])

    report = {
        "task": "P03",
        "stage": "selftest",
        "checks": {
            "F1_py_equals_js": f1_py == f1_js,
            "F2_py_differs_from_js": f2_py != f2_js,
            "F2_differs_in_h_payer": f2_py["h_payer"] != f2_js["h_payer"],
            "F2_differs_in_h_amount": f2_py["h_amount"] != f2_js["h_amount"],
            "default_E_S_is_S0_behaviour": default["h_amount"]
            == transform.E_S(typed, salt=transform.S0)["h_amount"],
            "oracle_F1_verdict": verdicts["SELFTEST-F1"][0],
            "oracle_F2_verdict": verdicts["SELFTEST-F2"][0],
            "oracle_F2_reason": verdicts["SELFTEST-F2"][1],
        },
        "passed": (
            f1_py == f1_js
            and f2_py != f2_js
            and verdicts["SELFTEST-F1"][0] == "Eq"
            # SPEC §6: a differing mandatory field is a Neq. The P03 prompt expected Eq here; the
            # oracle is correct and the prompt expectation was wrong (see TASK_REPORT_P03.md).
            and verdicts["SELFTEST-F2"][0] == "Neq"
            and verdicts["SELFTEST-F2"][1] == "FIELD_MISMATCH: h_payer"
        ),
    }
    return report


# ---------------------------------------------------------------------------------------------
# E1 — conformance (golden vectors + three-leg differential)
# ---------------------------------------------------------------------------------------------


def stage_e1() -> dict:
    vectors = json.loads((REPO_ROOT / GOLDEN_REL).read_text(encoding="utf-8"))
    per_type: collections.Counter = collections.Counter()
    failures: list[str] = []
    for index, vector in enumerate(vectors, start=1):
        per_type[vector["type"]] += 1
        try:
            digest = pipeline.compute_vector(vector).hex()
        except Exception as error:  # noqa: BLE001
            failures.append(f"#{index} {vector['type']}: {error!r}")
            continue
        if digest != vector["expected_output"]:
            failures.append(f"#{index} {vector['type']}: {digest} != {vector['expected_output']}")

    fixture = REPO_ROOT / SMOKE_FIXTURE_REL
    legs: dict[str, list[str]] = {}
    py = _run([sys.executable, str(REPO_ROOT / "scripts" / "smoke_py.py"), str(fixture)])
    legs["python"] = py.stdout.strip().splitlines() if py.returncode == 0 else []
    js = _run(["node", str(REPO_ROOT / "scripts" / "smoke_js.js"), str(fixture)])
    legs["javascript"] = js.stdout.strip().splitlines() if js.returncode == 0 else []
    go = _run(["go", "run", "./smoke", str(fixture.resolve())], cwd=REPO_ROOT / "go")
    legs["go"] = go.stdout.strip().splitlines() if go.returncode == 0 else []
    go_host = "host"
    if not legs["go"]:
        go_host = f"container:{CONTAINER}"
        script = (
            f"cd {CONTAINER_ROOT}/go && go run ./smoke "
            f"{CONTAINER_ROOT}/{SMOKE_FIXTURE_REL}"
        )
        done = _run(["docker", "exec", CONTAINER, "bash", "-c", script])
        legs["go"] = done.stdout.strip().splitlines() if done.returncode == 0 else []

    differential = 0
    for index in range(max((len(lines) for lines in legs.values()), default=0)):
        row = {name: (lines[index] if index < len(lines) else "<missing>") for name, lines in legs.items()}
        if len(set(row.values())) == 1:
            differential += 1

    return {
        "task": "P03",
        "stage": "E1",
        "description": "conformance: frozen golden vectors + Python/JavaScript/Go differential",
        "golden_vectors": {
            "total": len(vectors),
            "passed": len(vectors) - len(failures),
            "failed": len(failures),
            "by_type": dict(sorted(per_type.items())),
            "failures": failures[:10],
        },
        "differential": {
            "documents": len(legs["python"]),
            "byte_identical_all_legs": differential,
            "go_leg_host": go_host,
        },
        "passed": len(failures) == 0 and differential == len(legs["python"]) == 20,
    }



# ---------------------------------------------------------------------------------------------
# E2 — salt drift over the sealed corpus (run A with F1, run B with F2)
# ---------------------------------------------------------------------------------------------


def _corpus_pairs(regime_a: str, impl_a: str, regime_b: str, impl_b: str,
                  fixtures: dict[str, str]) -> tuple[list[tuple[str, str, dict, dict]], dict]:
    """Rebuild the corpus pairs and encode each side with its own salt regime."""
    rng = random.Random(SEED)
    validators = {"k12": validate_k12, "e9": validate_e9}
    pairs: list[tuple[str, str, dict, dict]] = []
    counts = collections.Counter(
        generated=0, reject=0, invalid=0, accepted=0
    )
    for schema, count in BASES.items():
        for base_index in range(count):
            base = make_base_event(base_index, schema, rng)
            for mutator in applicable_mutators(schema):
                counts["generated"] += 1
                doc_a, doc_b, _meta = mutate(mutator, base, rng, index=base_index)
                try:
                    typed_a = transform.T_S(doc_a, schema=schema)
                    typed_b = transform.T_S(doc_b, schema=schema)
                except Reject:
                    counts["reject"] += 1
                    continue
                record_a = pipeline.encode_with_regime(typed_a, regime_a, impl_a, fixtures=fixtures)
                record_b = pipeline.encode_with_regime(typed_b, regime_b, impl_b, fixtures=fixtures)
                if not (validators[schema](record_a) and validators[schema](record_b)):
                    counts["invalid"] += 1
                    continue
                counts["accepted"] += 1
                pairs.append((f"{mutator}-{schema}-{base_index:04d}", schema, record_a, record_b))
    return pairs, dict(counts)


def _verdict_counts(verdicts: dict[str, tuple[str, str]]) -> dict[str, int]:
    counts = collections.Counter(verdict[0] for verdict in verdicts.values())
    return {
        "Eq": counts.get("Eq", 0),
        "Neq": counts.get("Neq", 0),
        "Abstain": counts.get("Abstain", 0),
        "ParseError": counts.get("ParseError", 0) + counts.get("error", 0),
    }


def stage_e2(fixtures: dict[str, str]) -> dict:
    # Run A — F1 (locked): both sides use the same frozen salt pair.
    pairs_a, generated_a = _corpus_pairs("F1", "py", "F1", "js", fixtures)
    verdicts_a = boo_verdicts(pairs_a)
    # Run B — F2 (independent): the two sides were committed by different teams.
    pairs_b, generated_b = _corpus_pairs("F2", "py", "F2", "js", fixtures)
    verdicts_b = boo_verdicts(pairs_b)

    counts_a = _verdict_counts(verdicts_a)
    counts_b = _verdict_counts(verdicts_b)

    flips = [
        pair_id
        for pair_id, _, _, _ in pairs_a
        if verdicts_a[pair_id][0] == "Eq" and verdicts_b.get(pair_id, ("", ""))[0] == "Neq"
    ]
    comparable = counts_a["Eq"] + counts_a["Neq"]
    return {
        "task": "P03",
        "stage": "E2",
        "seed": SEED,
        "run_A": {
            "regime": "F1 locked (both sides: f1 payer/amount salts)",
            "generated": generated_a,
            "verdicts": counts_a,
        },
        "run_B": {
            "regime": "F2 independent (side a: py salts, side b: js salts)",
            "generated": generated_b,
            "verdicts": counts_b,
        },
        "salt_divergence": {
            "definition": (
                "share of pairs that the oracle accepts as Eq under F1 and reports Neq under F2 "
                "— i.e. the pairs whose only difference is the salt choice"
            ),
            "pairs_flipped_to_neq": len(flips),
            "comparable_pairs_run_a": comparable,
            "rate": (len(flips) / comparable) if comparable else 0.0,
            "examples": flips[:5],
        },
        "not_reported": (
            "SDR/UCR/SiDR/Coverage are NOT emitted: their definitions live in protocol section 5, "
            "which is still TO FREEZE; inventing them would be design, not measurement"
        ),
        "passed": counts_a["Neq"] == 0 and counts_a["Eq"] == 7250 and counts_a["Abstain"] == 500,
    }



# ---------------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------------

BLOCKED_STAGES = {
    "E3": (
        "multi-label classifier does not exist in the repository (no model, no labels, no "
        "train/test split); building one is research design, which the agent contract forbids"
    ),
    "E3b": "omission look-alike harness does not exist (protocol section 7 is still TO FREEZE)",
    "E4": (
        "baselines B0-B3 are undefined: protocol section 6 still reads 'TO FREEZE', and the "
        "Clopper-Pearson bounds presuppose a metric dictionary (section 5) that is also unfrozen"
    ),
    "E5": "not defined anywhere: the P03 prompt names E1-E5 but describes only E1-E4",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="P03 experiment orchestrator (selftest, E1, E2)")
    parser.add_argument("--only", default="selftest,e1,e2",
                        help="comma-separated subset of: selftest, e1, e2")
    parser.add_argument("--out-dir", default=OUT_DIR_REL)
    args = parser.parse_args(argv)

    wanted = {name.strip().lower() for name in args.only.split(",") if name.strip()}
    fixtures = pipeline.load_salt_fixtures()
    outputs: dict[str, pathlib.Path] = {}
    results: dict[str, bool] = {}

    if "selftest" in wanted:
        report = stage_selftest(fixtures)
        outputs["selftest"] = write_json("e0_salt_selftest.json", report)
        results["selftest"] = report["passed"]
        print("selftest:", json.dumps(report["checks"], sort_keys=True))

    if "e1" in wanted:
        report = stage_e1()
        outputs["E1"] = write_json("e1_conformance.json", report)
        results["E1"] = report["passed"]
        print("E1:", json.dumps({k: report[k] for k in ("golden_vectors", "differential")}, sort_keys=True)[:300])

    if "e2" in wanted:
        report = stage_e2(fixtures)
        outputs["E2"] = write_json("e2_drift_ucr.json", report)
        results["E2"] = report["passed"]
        print("E2:", json.dumps({"run_A": report["run_A"]["verdicts"],
                                 "run_B": report["run_B"]["verdicts"],
                                 "salt_divergence": report["salt_divergence"]}, sort_keys=True))

    for stage, reason in BLOCKED_STAGES.items():
        print(f"{stage}: SKIPPED — {reason}")

    print("---")
    for stage, ok in results.items():
        print(f"{stage}: {'PASS' if ok else 'FAIL'}")
    if not all(results.values()):
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

