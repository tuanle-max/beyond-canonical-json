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
import math
import pathlib
import random
import statistics
import subprocess
import sys
import time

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
# E3 / E3b / E4 — synthetic fault injection, baseline comparison (protocol §5/§6/§7, FROZEN P03b)
# ---------------------------------------------------------------------------------------------
#
# The protocol froze the *design*: 100 batches, four fault labels (Drift/Omission/Equivocation/
# Profile-mismatch), look-alike controls, and five methods (B0-B3 + Proposed). Everything below is a
# faithful operationalisation of that text; where a one-line definition admits more than one reading,
# the reading used here is written down next to the code so a reviewer can challenge it.
#
# What the detectors are made of: nothing new. `Proposed` = the frozen mechanisms already in the tree
# (profile pid from `configs/profile_*.yaml`, `T_S`/`E_S` re-canonicalisation with the locked salt, the
# Merkle root recomputation of `pipeline.s1_batch_root`, and the schema validators). The baselines are
# the deliberately weaker pipelines named in §6.

CIS_LEVEL = 0.95
BATCH_SIZE = 8
LABELS = ("D", "O", "E", "P")
LABEL_NAMES = {
    "D": "Drift (F2 salt)",
    "O": "Omission (one event dropped)",
    "E": "Equivocation (two roots, one batch id)",
    "P": "Profile mismatch (v1 manifest for v2 batch)",
}
# 100 batches = 20 clean controls + 4 fault families (20/20/20/10) + 10 precondition failures.
FAULT_PLAN = (("clean", 20), ("drift", 20), ("omission", 20), ("equivocation", 20),
              ("profile", 10), ("precondition", 10))
LOOKALIKE_PLAN = (("unexpired_sla", 20), ("delayed_event", 20), ("incomplete_stream", 20))


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function (Numerical Recipes, no SciPy in pins)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = 1.0 / (tiny if abs(d) < tiny else d)
    h = d
    for m in range(1, 301):
        m2 = 2 * m
        for numerator in (m * (b - m) * x / ((qam + m2) * (a + m2)),
                          -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1.0 + numerator * d
            d = 1.0 / (tiny if abs(d) < tiny else d)
            c = 1.0 + numerator / c
            c = tiny if abs(c) < tiny else c
            h *= d * c
        if abs(d * c - 1.0) < 3e-16:
            break
    return h


def _betai(a: float, b: float, x: float) -> float:
    """Regularised incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    log_bt = (math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
              + a * math.log(x) + b * math.log1p(-x))
    bt = math.exp(log_bt)
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _beta_quantile(p: float, a: float, b: float) -> float:
    """Inverse of I_x(a, b) by bisection (monotone in x, so 200 halvings are exact to 1e-16)."""
    low, high = 0.0, 1.0
    for _ in range(200):
        middle = (low + high) / 2.0
        if _betai(a, b, middle) < p:
            low = middle
        else:
            high = middle
    return (low + high) / 2.0


def clopper_pearson(k: int, n: int, level: float = CIS_LEVEL) -> tuple[float, float]:
    """Exact (Clopper-Pearson) two-sided interval for a binomial proportion."""
    if n <= 0:
        return (0.0, 0.0)
    alpha = 1.0 - level
    low = 0.0 if k == 0 else _beta_quantile(alpha / 2.0, k, n - k + 1)
    high = 1.0 if k == n else _beta_quantile(1.0 - alpha / 2.0, k + 1, n - k)
    return (round(low, 6), round(high, 6))


def proportion(k: int, n: int) -> dict:
    """Point estimate plus the §5 Clopper-Pearson interval."""
    low, high = clopper_pearson(k, n)
    return {"k": k, "n": n, "point": round(k / n, 6) if n else 0.0,
            "ci95_low": low, "ci95_high": high}


_PROFILE_CACHE: dict[str, bytes] = {}
EXPECTED_PIDS = {"v1": "5bc0233d", "v2": "c8028de1"}


def profile_pid(version: str) -> bytes:
    """``pid = sha256(JCS(manifest))`` for a frozen profile manifest (cached, self-checking)."""
    if version not in _PROFILE_CACHE:
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        from canonlint import load_profile  # repo script; no dependency outside pins/

        name = "profile_v1.yaml" if version == "v1" else "profile_v2.yaml"
        pid = pipeline.compute_pid(load_profile(REPO_ROOT / "configs" / name))
        if not pid.hex().startswith(EXPECTED_PIDS[version]):
            raise SystemExit(f"profile {version}: pid {pid.hex()[:8]} != {EXPECTED_PIDS[version]}")
        _PROFILE_CACHE[version] = pid
    return _PROFILE_CACHE[version]


def _encode_docs(docs, fixtures, regime, implementation, schema="k12"):
    """Canonicalise raw documents with a given salt regime and implementation name."""
    return [
        pipeline.encode_with_regime(transform.T_S(doc, schema=schema), regime, implementation,
                                    fixtures=fixtures)
        for doc in docs
    ]


def _root_of(records, profile):
    return pipeline.s1_batch_root(records, pid_32=profile_pid(profile)).hex()


def _receipt(batch_id, records, profile, *, stream_complete=True):
    """Audit envelope: the listed events, the sealed root and the manifest pid that sealed it."""
    return {
        "batch_id": batch_id,
        "records": records,
        "root": _root_of(records, profile),
        "profile": profile,
        "claimed_pid": profile_pid(profile).hex(),
        "stream_complete": stream_complete,
    }


def _other_docs(base, rng, count=BATCH_SIZE):
    """A disjoint event set, used to build genuinely different views of one batch id."""
    return [make_base_event(base + offset, "k12", rng) for offset in range(count)]


def _epoch_of(index: int) -> str:
    """The profile the audit pins for a batch: v1 for the first half, v2 afterwards.

    This is what makes the profile-mismatch label detectable at all — a profile-aware CI knows which
    manifest was in force, whereas B0-B3 have no notion of a manifest epoch.
    """
    return "v1" if index < 50 else "v2"


def _shifted_offset(timestamp: str) -> str:
    """Re-render an ISO-8601 UTC timestamp with a +07:00 offset (same instant, different bytes)."""
    from datetime import datetime, timedelta, timezone

    stamp = datetime.strptime(timestamp.split(".")[0], "%Y-%m-%dT%H:%M:%S")
    shifted = stamp.replace(tzinfo=timezone.utc).astimezone(timezone(timedelta(hours=7)))
    return shifted.strftime("%Y-%m-%dT%H:%M:%S") + "+07:00"



def build_fault_batches(fixtures):
    """100 batches: 20 clean, 20 drift, 20 omission, 20 equivocation, 10 profile, 10 precondition."""
    rng = random.Random(SEED)
    batches = []
    index = 0
    for kind, count in FAULT_PLAN:
        for _ in range(count):
            batch_id = f"B{index:03d}"
            docs = [make_base_event(index * BATCH_SIZE + offset, "k12", rng)
                    for offset in range(BATCH_SIZE)]
            sealed = _encode_docs(docs, fixtures, "F1", "py")
            epoch = _epoch_of(index)
            truth, precondition_ok, note = [], True, ""
            docs_b = docs  # each side's own view; the fault families below change it where they must

            if kind == "clean":
                left = _receipt(batch_id, sealed, epoch)
                right = _receipt(batch_id, sealed, epoch)
                note = "two independent receipts of the same batch"
            elif kind == "drift":
                left = _receipt(batch_id, sealed, epoch)
                right = _receipt(batch_id, _encode_docs(docs, fixtures, "F2", "js"), epoch)
                truth, note = ["D"], "same events re-committed by a team using independent (F2) salts"
            elif kind == "omission":
                left = _receipt(batch_id, sealed, epoch)
                right = {"batch_id": batch_id, "records": sealed[:-1],
                         "root": _root_of(sealed, epoch), "profile": epoch,
                         "claimed_pid": profile_pid(epoch).hex(), "stream_complete": True}
                docs_b = docs[:-1]
                truth, note = ["O"], "one event dropped, sealed root kept"
            elif kind == "equivocation":
                left = _receipt(batch_id, sealed, epoch)
                docs_b = _other_docs(900_000 + index * BATCH_SIZE, rng)
                other = _encode_docs(docs_b, fixtures, "F1", "py")
                right = _receipt(batch_id, other, epoch)
                truth, note = ["E"], "one batch id, two mutually inconsistent signed roots"
            elif kind == "profile":
                left = _receipt(batch_id, sealed, "v1")
                right = _receipt(batch_id, sealed, "v1")
                truth = ["P"]
                note = f"receipt declares v1 while the audit pins {epoch} for this batch"
            else:  # precondition
                left = _receipt(batch_id, sealed, epoch)
                docs_b = _other_docs(700_000 + index * BATCH_SIZE, rng)
                other = _encode_docs(docs_b, fixtures, "F1", "py")
                right = _receipt(f"{batch_id}-other", other, epoch)
                precondition_ok = False
                note = "BatchID mismatch between the two receipts (§7 prerequisite for UNKNOWN)"

            batches.append({
                "batch_id": batch_id,
                "kind": kind,
                "schema": "k12",
                "epoch_profile": epoch,
                "docs": {"a": docs, "b": docs_b},
                "receipts": {"a": left, "b": right},
                "truth": truth,
                "precondition_ok": precondition_ok,
                "note": note,
            })
            index += 1
    return batches


def build_lookalikes(fixtures):
    """60 omission look-alikes: legitimate differences that must NOT be labelled ``O`` (§7, E3b).

    * ``unexpired_sla`` — the same events rendered with a different timezone offset: the raw bytes
      differ (so B0/B1 raise) but ``T_S`` normalises them to the same commitment.
    * ``delayed_event`` — the receipt sealed the 7 events it had at cut-off, the monitor sealed 8: one
      view is contained in the other, so the difference is coverage, not omission.
    * ``incomplete_stream`` — the receipt declares ``stream_complete: false``: the audit cannot conclude.
    """
    rng = random.Random(SEED + 1)
    controls = []
    index = 0
    for kind, count in LOOKALIKE_PLAN:
        for _ in range(count):
            batch_id = f"C{index:03d}"
            docs = [make_base_event(500_000 + index * BATCH_SIZE + offset, "k12", rng)
                    for offset in range(BATCH_SIZE)]
            sealed = _encode_docs(docs, fixtures, "F1", "py")
            epoch = _epoch_of(index % 100)
            docs_a, docs_b = docs, docs

            if kind == "unexpired_sla":
                shifted = [dict(doc, timestamp=_shifted_offset(doc["timestamp"])) for doc in docs]
                left = _receipt(batch_id, sealed, epoch)
                right = _receipt(batch_id, _encode_docs(shifted, fixtures, "F1", "py"), epoch)
                docs_b = shifted
            elif kind == "delayed_event":
                left = _receipt(batch_id, sealed[:-1], epoch)
                right = _receipt(batch_id, sealed, epoch)
                docs_a = docs[:-1]
            else:  # incomplete_stream
                left = _receipt(batch_id, sealed, epoch)
                right = _receipt(batch_id, sealed, epoch, stream_complete=False)

            controls.append({
                "batch_id": batch_id,
                "kind": kind,
                "schema": "k12",
                "epoch_profile": epoch,
                "docs": {"a": docs_a, "b": docs_b},
                "receipts": {"a": left, "b": right},
                "truth": [],
                "precondition_ok": True,
                "note": kind,
            })
            index += 1
    return controls



# ---------------------------------------------------------------------------------------------
# Detectors — Proposed (canonlint-style) and the four §6 baselines
# ---------------------------------------------------------------------------------------------

REFERENCE_REGIME, REFERENCE_IMPL = "F1", "py"
VALIDATORS = {"k12": validate_k12, "e9": validate_e9}


def _jcs_docs(docs) -> bytes:
    """RFC 8785 bytes of a document set — the only thing a byte-level CI can see."""
    return b"\n".join(pipeline.canonical_record_bytes(doc) for doc in docs)


def _business_fields(docs, schema) -> list:
    """Business-rule normalisation *without* a witness: ``T_S`` minus the two commitments."""
    normalised = []
    for doc in docs:
        typed = transform.T_S(doc, schema=schema)
        normalised.append({key: value for key, value in typed.items()
                           if key not in {"payer_preimage", "amount_minor_units"}})
    return normalised


def _ids(records) -> collections.Counter:
    return collections.Counter(record["idem_key"] for record in records)


def _contained(left, right) -> bool:
    """True when one view is a sub-multiset of the other (coverage artefact, not divergence)."""
    small, large = (_ids(left), _ids(right)) if len(left) <= len(right) else (_ids(right), _ids(left))
    return all(count <= large.get(key, 0) for key, count in small.items())


def _reference_commitments(docs, schema, fixtures) -> list:
    """Re-commit each event with the *auditor's* locked salt: the only way to see salt drift."""
    payer, amount = pipeline.salt_pair(REFERENCE_REGIME, REFERENCE_IMPL, fixtures=fixtures)
    return [
        (record["h_payer"], record["h_amount"])
        for record in (transform.E_S(transform.T_S(doc, schema=schema), payer_salt=payer,
                                     amount_salt=amount) for doc in docs)
    ]



def detect_proposed(batch, fixtures) -> tuple[set, str, list]:
    """Profile-aware detector: epoch pin, commitment replay, root replay, coverage rules.

    Returns ``(labels, verdict, reasons)`` where ``verdict`` is ``Eq`` (nothing to report), ``Neq``
    (at least one label) or ``UNKNOWN`` (a precondition failed — §7 asks for that rate).
    """
    left, right = batch["receipts"]["a"], batch["receipts"]["b"]
    if not batch["precondition_ok"] or left["batch_id"] != right["batch_id"]:
        return set(), "UNKNOWN", ["BatchID mismatch: the two receipts cannot be bound together"]
    if not left["stream_complete"] or not right["stream_complete"]:
        return set(), "UNKNOWN", ["stream_complete = false: coverage unknown, no label is justified"]

    labels: set = set()
    reasons: list = []

    # (1) profile epoch — the audit knows which manifest was in force for this batch
    for side, receipt in (("a", left), ("b", right)):
        if receipt["profile"] != batch["epoch_profile"]:
            labels.add("P")
            reasons.append(f"{side}: declared profile {receipt['profile']} but the epoch pins "
                           f"{batch['epoch_profile']}")
        if receipt["claimed_pid"] != profile_pid(receipt["profile"]).hex():
            labels.add("P")
            reasons.append(f"{side}: claimed pid does not belong to the declared manifest")

    # (2) root replay: the listed events must reproduce the sealed root
    replay: dict = {}
    for side, receipt in (("a", left), ("b", right)):
        try:
            recomputed = pipeline.s1_batch_root(
                receipt["records"], pid_32=profile_pid(receipt["profile"])
            ).hex()
        except Exception as error:  # noqa: BLE001 - an unreadable receipt is an abstention
            return labels, "UNKNOWN", reasons + [f"{side}: root replay failed ({error!r})"]
        replay[side] = recomputed == receipt["root"]
        if not replay[side]:
            reasons.append(f"{side}: listed events do not reproduce the sealed root")

    # (3) drift: identical content under one locked salt, different stored commitments
    reference = {
        side: _reference_commitments(batch["docs"][side], batch["schema"], fixtures)
        for side in ("a", "b")
    }
    content_equal = reference["a"] == reference["b"]
    drift = False
    for side in ("a", "b"):
        stored = batch["receipts"][side]["records"]
        if len(stored) == len(reference[side]):
            drift = drift or any(
                (record["h_payer"], record["h_amount"]) != commitment
                for record, commitment in zip(stored, reference[side])
            )

    roots_differ = left["root"] != right["root"]
    contained = _contained(left["records"], right["records"])
    if content_equal and drift and roots_differ:
        labels.add("D")
        reasons.append("same events, different commitments: the two sides used different salts")
    if not contained and replay["a"] and replay["b"] and roots_differ:
        labels.add("E")
        reasons.append("one batch id, two self-consistent but incompatible roots")
    if (contained and len(left["records"]) != len(right["records"])
            and not (replay["a"] and replay["b"])):
        labels.add("O")
        reasons.append("the shorter view cannot reproduce the sealed root that covers the longer one")

    if labels:
        return labels, "Neq", reasons
    if contained and len(left["records"]) != len(right["records"]):
        return set(), "UNKNOWN", reasons + [
            "views differ only by coverage (late or partial delivery): no label is justified"
        ]
    return set(), "Eq", reasons



def flag_b0(batch) -> bool:
    """B0 — raw RFC 8785 bytes of the two submitted documents, no profile, no normalisation."""
    return _jcs_docs(batch["docs"]["a"]) != _jcs_docs(batch["docs"]["b"])


def flag_b1(batch) -> bool:
    """B1 — B0 plus JSON Schema validation (syntactic only, §6)."""
    if flag_b0(batch):
        return True
    validator = VALIDATORS[batch["schema"]]
    return any(not validator(record)
               for side in ("a", "b")
               for record in batch["receipts"][side]["records"])


def flag_b2(batch) -> bool:
    """B2 — B0 plus the ad-hoc business normalisation, but no manifest and no frozen vectors."""
    return (_business_fields(batch["docs"]["a"], batch["schema"])
            != _business_fields(batch["docs"]["b"], batch["schema"]))


def vector_gate() -> tuple:
    """B3's only signal: does the canonicaliser still reproduce the frozen vector set?

    A differential CI guards the *implementation*; on a dataset whose faults live in the data it has
    nothing to say, which is exactly the gap §6 asks E4 to quantify.
    """
    vectors = json.loads((REPO_ROOT / GOLDEN_REL).read_text(encoding="utf-8"))
    for vector in vectors:
        if pipeline.compute_vector(vector).hex() != vector["expected_output"]:
            return False, f"vector {vector['type']} diverges from the frozen expectation"
    return True, "200/200 frozen vectors reproduced"


METHODS = ("B0", "B1", "B2", "B3", "Proposed")


def _method_flags(batch, b3_ok: bool, fixtures) -> dict:
    """One binary anomaly decision per method, timed (overhead is a §5 metric)."""
    decisions = {}
    for name, call in (("B0", flag_b0), ("B1", flag_b1), ("B2", flag_b2)):
        started = time.perf_counter()
        decisions[name] = bool(call(batch))
        decisions[f"{name}_seconds"] = time.perf_counter() - started
    # B3 is a single global gate: the implementation either still reproduces the frozen vectors or it
    # does not, so every batch gets the same verdict. It is timed once in stage_e4.
    decisions["B3"] = not b3_ok
    decisions["B3_seconds"] = 0.0
    started = time.perf_counter()
    labels, verdict, _reasons = detect_proposed(batch, fixtures)
    decisions["Proposed"] = bool(labels)
    decisions["Proposed_verdict"] = verdict
    decisions["Proposed_seconds"] = time.perf_counter() - started
    return decisions


def _percentile(values, fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = min(len(ordered) - 1, max(0, int(round(fraction * (len(ordered) - 1)))))
    return ordered[position]



# ---------------------------------------------------------------------------------------------
# Stage E3 — multi-label classifier metrics (§7)
# ---------------------------------------------------------------------------------------------


def _label_metrics(pairs) -> dict:
    """Precision / recall / F1 per label from ``(truth, predicted)`` label-set pairs."""
    metrics = {}
    for label in LABELS:
        true_positive = sum(1 for truth, pred in pairs if label in truth and label in pred)
        false_positive = sum(1 for truth, pred in pairs if label not in truth and label in pred)
        false_negative = sum(1 for truth, pred in pairs if label in truth and label not in pred)
        precision = proportion(true_positive, true_positive + false_positive)
        recall = proportion(true_positive, true_positive + false_negative)
        denominator = precision["point"] + recall["point"]
        metrics[label] = {
            "name": LABEL_NAMES[label],
            "tp": true_positive,
            "fp": false_positive,
            "fn": false_negative,
            "support": true_positive + false_negative,
            "precision": precision,
            "recall": recall,
            "f1": round(2 * precision["point"] * recall["point"] / denominator, 6) if denominator else 0.0,
        }
    return metrics


def _negative_control_ucr() -> dict:
    """§5 UCR — the frozen negative controls must never collapse to ``Eq``."""
    golden = json.loads((REPO_ROOT / "crates/boo/tests/golden_set.json").read_text(encoding="utf-8"))
    pairs = [(item["id"], item["schema"], item["a"], item["b"])
             for item in golden["pairs"] if item["expected"] == "Neq"]
    verdicts = boo_verdicts(pairs)
    collapsed = sum(1 for verdict, _reason in verdicts.values() if verdict == "Eq")
    return {"metric": "UCR", "definition": "collapsed_negative_control_pairs / total_negative_control_pairs",
            "collapsed": collapsed, "total": len(pairs), **proportion(collapsed, len(pairs))}


def _corpus_sdr() -> dict:
    """§5 SDR taken from the sealed E2 result (F1=Eq and F2=Neq), if that artefact exists."""
    path = REPO_ROOT / OUT_DIR_REL / "e2_drift_ucr.json"
    if not path.exists():
        return {"metric": "SDR", "source": "absent", "note": "run E2 to populate the corpus SDR"}
    report = json.loads(path.read_text(encoding="utf-8"))
    divergence = report["salt_divergence"]
    return {"metric": "SDR", "source": f"{OUT_DIR_REL}/e2_drift_ucr.json",
            "definition": "detected_drift_pairs / total_drift_pairs (F1=Eq AND F2=Neq)",
            **proportion(divergence["pairs_flipped_to_neq"], divergence["comparable_pairs_run_a"])}


def stage_e3(fixtures) -> dict:
    batches = build_fault_batches(fixtures)
    rows = []
    unknown = 0
    for batch in batches:
        labels, verdict, reasons = detect_proposed(batch, fixtures)
        rows.append({
            "batch_id": batch["batch_id"],
            "kind": batch["kind"],
            "truth": sorted(batch["truth"]),
            "predicted": sorted(labels),
            "verdict": verdict,
            "exact_match": sorted(labels) == sorted(batch["truth"]),
            "reasons": reasons[:2],
        })
        if verdict == "UNKNOWN":
            unknown += 1

    scorable = [(set(row["truth"]), set(row["predicted"])) for row in rows
                if row["verdict"] != "UNKNOWN"]
    metrics = _label_metrics(scorable)

    # Cross-check the record-level oracle on the batches it can actually judge (clean vs drift).
    clean_sample = [batch for batch in batches if batch["kind"] == "clean"][:3]
    drift_sample = [batch for batch in batches if batch["kind"] == "drift"][:3]
    sample = clean_sample + drift_sample
    cross_pairs = [(batch["batch_id"], batch["schema"],
                    batch["receipts"]["a"]["records"][0], batch["receipts"]["b"]["records"][0])
                   for batch in sample]
    oracle = boo_verdicts(cross_pairs) if cross_pairs else {}
    cross_check = {
        "scope": "first record pair of 6 clean/drift batches (the pair oracle judges records, not batches)",
        "agree": sum(1 for batch in sample
                     if oracle.get(batch["batch_id"], ("", ""))[0]
                     == ("Eq" if batch["kind"] == "clean" else "Neq")),
        "total": len(sample),
        "verdicts": {batch["batch_id"]: oracle.get(batch["batch_id"], ("", ""))[0]
                     for batch in sample},
    }

    exact = sum(1 for row in rows if row["exact_match"])
    report = {
        "task": "P03b",
        "stage": "E3",
        "protocol": "§7 (FROZEN P03b)",
        "seed": SEED,
        "dataset": {
            "batches": len(batches),
            "plan": {kind: count for kind, count in FAULT_PLAN},
            "batch_size": BATCH_SIZE,
            "schema": "k12",
            "salt_regime": "F1 locked for sealing, F2 independent for the drift injection",
        },
        "per_label": metrics,
        "macro_f1": round(sum(item["f1"] for item in metrics.values()) / len(LABELS), 6),
        "exact_match": proportion(exact, len(rows)),
        "unknown_rate": {**proportion(unknown, len(batches)),
                         "note": "§7: UNKNOWN when a precondition (BatchID, stream completeness) fails"},
        "section5_metrics": {"SDR": _corpus_sdr(), "UCR": _negative_control_ucr()},
        "oracle_cross_check": cross_check,
        "labels_detail": [
            {"batch_id": row["batch_id"], "kind": row["kind"], "truth": row["truth"],
             "predicted": row["predicted"], "verdict": row["verdict"]}
            for row in rows
        ],
        "passed": (exact == len(rows)
                   and all(item["f1"] == 1.0 for item in metrics.values())),
    }
    return report



# ---------------------------------------------------------------------------------------------
# Stage E3b — omission look-alikes (§7, FAR)
# ---------------------------------------------------------------------------------------------


def stage_e3b(fixtures) -> dict:
    controls = build_lookalikes(fixtures)
    rows = []
    labeled_omission = 0
    abstained = 0
    for control in controls:
        labels, verdict, reasons = detect_proposed(control, fixtures)
        if verdict == "UNKNOWN":
            abstained += 1
        if "O" in labels:
            labeled_omission += 1
        rows.append({"batch_id": control["batch_id"], "kind": control["kind"],
                     "predicted": sorted(labels), "verdict": verdict, "reasons": reasons[:2]})
    per_kind = {kind: {"total": sum(1 for row in rows if row["kind"] == kind),
                       "labeled_O": sum(1 for row in rows if row["kind"] == kind and "O" in row["predicted"])}
                for kind, _count in LOOKALIKE_PLAN}
    far = {"metric": "Omission FAR",
           "definition": "look_alike_pairs_labeled_O / total_look_alike_pairs",
           **proportion(labeled_omission, len(controls))}
    return {
        "task": "P03b",
        "stage": "E3b",
        "protocol": "§7 (FROZEN P03b)",
        "seed": SEED,
        "controls": {"total": len(controls), "plan": {k: c for k, c in LOOKALIKE_PLAN}},
        "per_kind": per_kind,
        "abstained_unknown": {**proportion(abstained, len(controls)),
                              "expected_by_protocol": "UNKNOWN or no O label"},
        "omission_far": far,
        "rows": rows,
        "passed": labeled_omission == 0,
    }


# ---------------------------------------------------------------------------------------------
# Stage E4 — baselines B0-B3 vs Proposed (§6, §7)
# ---------------------------------------------------------------------------------------------


def stage_e4(fixtures) -> dict:
    batches = build_fault_batches(fixtures)
    controls = build_lookalikes(fixtures)

    started = time.perf_counter()
    b3_ok, b3_note = vector_gate()
    b3_seconds = time.perf_counter() - started

    faulted = [batch for batch in batches if batch["truth"] and batch["precondition_ok"]]
    clean = [batch for batch in batches if not batch["truth"] and batch["precondition_ok"]]
    negatives = clean + controls
    faulted_ids = {id(batch) for batch in faulted}

    timings: dict = {name: [] for name in METHODS}
    timings["B3"] = [b3_seconds]
    verdicts_by_method: dict = {name: {"hit": 0, "miss": 0, "flagged_negative": 0} for name in METHODS}

    for batch in faulted + negatives:
        decisions = _method_flags(batch, b3_ok, fixtures)
        for name in METHODS:
            timings[name].append(decisions[f"{name}_seconds"])
            if id(batch) in faulted_ids:
                verdicts_by_method[name]["hit" if decisions[name] else "miss"] += 1
            elif decisions[name]:
                verdicts_by_method[name]["flagged_negative"] += 1

    per_method = {}
    for name in METHODS:
        counts = verdicts_by_method[name]
        overhead = timings[name]
        per_method[name] = {
            "recall": proportion(counts["hit"], len(faulted)),
            "fpr": proportion(counts["flagged_negative"], len(negatives)),
            "fpr_upper_one_sided": round(clopper_pearson(counts["flagged_negative"],
                                                        len(negatives))[1], 6),
            "overhead_seconds": {
                "mean": round(statistics.fmean(overhead), 6) if overhead else 0.0,
                "p95": round(_percentile(overhead, 0.95), 6),
                "n": len(overhead),
            },
        }

    return {
        "task": "P03b",
        "stage": "E4",
        "protocol": "§6 + §7 (FROZEN P03b)",
        "seed": SEED,
        "budget": {
            "fault_batches": len(faulted),
            "negative_batches": len(negatives),
            "negative_breakdown": {"clean": len(clean), "lookalikes": len(controls)},
            "equal_for_every_method": True,
            "rule_note": "§6 'equal vector budget' had no Lead text (see protocol, ESCALATED @P03b); "
                         "all methods consume the identical batch list, so the budget is equal by "
                         "construction",
        },
        "b3_vector_gate": {"passes": b3_ok, "note": b3_note,
                           "seconds": round(b3_seconds, 6)},
        "per_method": per_method,
        "reproducibility_note": (
            "Every count in this file is deterministic (seed 42, sealed corpus, frozen vectors). The "
            "overhead_seconds block is wall-clock of THIS run and is machine dependent by nature; it is "
            "reported because §5 asks for mean and p95 execution time."
        ),
        "passed": (per_method["Proposed"]["recall"]["point"] == 1.0
                   and per_method["Proposed"]["fpr"]["point"] == 0.0
                   and b3_ok),
    }


BLOCKED_STAGES = {
    "E5": (
        "not defined anywhere: neither the P03 nor the P03b prompt describes E5, and protocol "
        "§8-§10 (decision rules, artifact plan) are still TO FREEZE"
    ),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="P03/P03b experiment orchestrator (selftest, E1, E2, E3, E3b, E4)")
    parser.add_argument("--only", default="selftest,e1,e2,e3,e3b,e4",
                        help="comma-separated subset of: selftest, e1, e2, e3, e3b, e4")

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

    if "e3" in wanted:
        report = stage_e3(fixtures)
        outputs["E3"] = write_json("e3_classifier.json", report)
        results["E3"] = report["passed"]
        print("E3:", json.dumps({"macro_f1": report["macro_f1"],
                                 "exact_match": report["exact_match"],
                                 "unknown_rate": report["unknown_rate"]["point"]}, sort_keys=True))

    if "e3b" in wanted:
        report = stage_e3b(fixtures)
        outputs["E3b"] = write_json("e3b_omission_far.json", report)
        results["E3b"] = report["passed"]
        print("E3b:", json.dumps({"omission_far": report["omission_far"],
                                  "per_kind": report["per_kind"]}, sort_keys=True))

    if "e4" in wanted:
        report = stage_e4(fixtures)
        outputs["E4"] = write_json("e4_baselines.json", report)
        results["E4"] = report["passed"]
        print("E4:", json.dumps({name: {"recall": item["recall"]["point"],
                                        "fpr": item["fpr"]["point"]}
                                 for name, item in report["per_method"].items()}, sort_keys=True))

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

