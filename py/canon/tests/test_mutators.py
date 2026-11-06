"""Mutator tests and the BOO cross-check (P01.2 §2.2/§2.3/§2.4).

The cross-check drives the **Rust oracle** (``boo check``) over 50 base events × every applicable
mutator = 500 pairs (seed 42) and compares its verdict with the mutator's ``intended_verdict``.

The oracle is a Linux ELF binary in this repository (the Windows host has no MSVC linker, see the
P01.1 report), so the cross-check runs where the binary can execute — set ``BOO_BIN`` (the P01.2 run
log does this inside the Linux container). Without a runnable binary the test skips explicitly
instead of silently passing.
"""

from __future__ import annotations

import json
import os
import pathlib
import random
import subprocess
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "py"))

from canon.mutators import (  # noqa: E402
    MATRIX_A,
    MATRIX_B,
    MUTATOR_INFO,
    applicable_mutators,
    make_base_event,
    mutate,
)
from canon.transform import E_S, T_S, Reject  # noqa: E402

SEED = 42
CROSSCHECK_BASES = {"k12": 50, "e9": 50}
BOO_TIMEOUT_SECONDS = 30
MIN_AGREEMENT = 0.99


# ------------------------------------------------------------------ matrices (§2.2)
def test_matrices_match_the_spec():
    assert MATRIX_A == ("M1", "M3", "M4", "M5", "M6", "M7", "M8")
    assert MATRIX_B == ("M2", "M9", "M10")
    assert set(MATRIX_A) | set(MATRIX_B) == set(MUTATOR_INFO)
    assert len(MATRIX_A) == 7 and len(MATRIX_B) == 3


def test_applicability_by_schema():
    assert applicable_mutators("k12") == MATRIX_A
    assert applicable_mutators("e9") == MATRIX_A + MATRIX_B
    with pytest.raises(ValueError):
        applicable_mutators("k9")


@pytest.mark.parametrize("schema", ["k12", "e9"])
def test_every_mutator_yields_a_pair_with_meta(schema):
    rng = random.Random(SEED)
    base = make_base_event(3, schema, rng)
    for mutator in applicable_mutators(schema):
        doc_a, doc_b, meta = mutate(mutator, base, rng, index=3)
        assert isinstance(doc_a, dict) and isinstance(doc_b, dict)
        assert doc_a != doc_b, f"{mutator} produced two identical raw events"
        assert set(meta) >= {"class", "target", "intended_eq", "intended_verdict", "expected_stage"}
        assert meta["mutator"] == mutator
        assert meta["expected_stage"] in {"accepted", "invalid", "reject"}


@pytest.mark.parametrize("schema", ["k12", "e9"])
def test_mutators_never_touch_commitments(schema):
    """Mutation happens on the raw event; commitments are produced afterwards by E_S (§2.1)."""
    rng = random.Random(SEED)
    base = make_base_event(5, schema, rng)
    for mutator in applicable_mutators(schema):
        doc_a, doc_b, _ = mutate(mutator, base, rng, index=5)
        for doc in (doc_a, doc_b):
            assert "h_payer" not in doc and "h_amount" not in doc


# ------------------------------------------------------------------ pre-BOO outcomes
def _outcome(doc, schema):
    try:
        return E_S(T_S(doc, schema=schema))
    except Reject as reject:
        return reject.reason


def _comparable(record):
    """Drop ``metadata``: the BOO uses it only for sufficiency (§5), it is never a compared field."""
    if not isinstance(record, dict):
        return record
    return {key: value for key, value in record.items() if key != "metadata"}


@pytest.mark.parametrize("index", [4, 5])  # parity-dependent mutators: M8 and M10
@pytest.mark.parametrize("schema", ["k12", "e9"])
def test_pre_boo_outcome_matches_the_intended_stage(schema, index):
    rng = random.Random(SEED)
    base = make_base_event(index, schema, rng)
    for mutator in applicable_mutators(schema):
        doc_a, doc_b, meta = mutate(mutator, base, rng, index=index)
        left, right = _outcome(doc_a, schema), _outcome(doc_b, schema)
        if meta["expected_stage"] == "reject":
            assert isinstance(right, str) or isinstance(left, str), f"{mutator} should reject"
            continue
        assert isinstance(left, dict) and isinstance(right, dict), f"{mutator} should transform"
        same = _comparable(left) == _comparable(right)
        if meta["intended_verdict"] in {"Eq", "Abstain"}:
            assert same, f"{mutator}/{index}: expected an equal canonical record"
        else:
            assert not same, f"{mutator}/{index}: expected different canonical records"
        if meta["intended_verdict"] == "Abstain":
            # The abstention must come from missing business metadata, not from a value difference.
            assert left["metadata"] != right["metadata"], f"{mutator}/{index}: metadata should differ"


def test_m10_produces_reject_cases():
    rng = random.Random(SEED)
    base = make_base_event(0, "e9", rng)
    stages = [mutate("M10", base, rng, index=i)[2]["expected_stage"] for i in range(10)]
    assert "reject" in stages, "M10 must yield an ambiguity reject (funnel Nrej > 0)"
    assert "accepted" in stages, "M10 must also yield the resolvable compound case"


def test_m8_produces_abstain_cases():
    rng = random.Random(SEED)
    base = make_base_event(0, "k12", rng)
    verdicts = [mutate("M8", base, rng, index=i)[2]["intended_verdict"] for i in range(10)]
    assert "Abstain" in verdicts, "M8 must yield the missing-unit case (funnel Nund > 0)"
    odd_doc_b = mutate("M8", base, rng, index=1)[1]
    assert "unit" not in odd_doc_b["metadata"], "the abstain case must drop metadata.unit"


# ------------------------------------------------------------------ BOO cross-check (§2.4)
def _runnable(binary: pathlib.Path) -> bool:
    try:
        subprocess.run([str(binary)], capture_output=True, timeout=BOO_TIMEOUT_SECONDS)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def boo_binary() -> pathlib.Path | None:
    """Locate a *runnable* oracle binary: explicit ``BOO_BIN`` first, then the local build."""
    explicit = os.environ.get("BOO_BIN")
    if explicit:
        candidate = pathlib.Path(explicit)
        return candidate if candidate.exists() and _runnable(candidate) else None
    for relative in ("crates/boo/target/release/boo", "crates/boo/target/debug/boo"):
        candidate = REPO_ROOT / relative
        if candidate.exists() and _runnable(candidate):
            return candidate
    return None


def run_boo(binary: pathlib.Path, schema: str, pair_path: pathlib.Path) -> tuple[str, str]:
    completed = subprocess.run(
        [str(binary), "check", "--schema", schema, "--pair", str(pair_path)],
        capture_output=True,
        text=True,
        timeout=BOO_TIMEOUT_SECONDS,
    )
    payload = json.loads(completed.stdout) if completed.stdout.strip() else {}
    return payload.get("verdict", f"ParseError{completed.returncode}"), payload.get("reason", "")


def test_boo_crosscheck_over_500_pairs(tmp_path):
    """P01.2 §2.4: 50 bases/schema × every applicable mutator, verdict vs ``intended_verdict``."""
    binary = boo_binary()
    if binary is None:
        pytest.skip("no runnable boo binary (set BOO_BIN; see the P01.2 run log)")

    rng = random.Random(SEED)
    compared = 0
    matched = 0
    excluded: list[str] = []
    mismatches: list[str] = []

    for schema, count in CROSSCHECK_BASES.items():
        for base_index in range(count):
            base = make_base_event(base_index, schema, rng)
            for mutator in applicable_mutators(schema):
                doc_a, doc_b, meta = mutate(mutator, base, rng, index=base_index)
                try:
                    record_a = E_S(T_S(doc_a, schema=schema))
                    record_b = E_S(T_S(doc_b, schema=schema))
                except Reject as reject:
                    excluded.append(f"{mutator}/{schema}/{base_index}: {reject.reason}")
                    continue
                pair_path = tmp_path / f"{mutator}_{schema}_{base_index}.json"
                pair_path.write_text(
                    json.dumps({"a": record_a, "b": record_b}), encoding="utf-8", newline="\n"
                )
                verdict, reason = run_boo(binary, schema, pair_path)
                compared += 1
                if verdict == meta["intended_verdict"]:
                    matched += 1
                else:
                    mismatches.append(
                        f"{mutator} {schema} base={base_index}: "
                        f"intended={meta['intended_verdict']} boo={verdict} ({reason})"
                    )

    rate = matched / compared if compared else 0.0
    print(
        f"boo crosscheck: generated={compared + len(excluded)} compared={compared} "
        f"matched={matched} excluded={len(excluded)} rate={rate:.4f}"
    )
    if mismatches:
        print("mismatches:\n" + "\n".join(mismatches[:20]))
    assert compared >= 400, f"only {compared} comparable pairs"
    assert rate >= MIN_AGREEMENT, (
        f"agreement {rate:.4f} < {MIN_AGREEMENT}: " + "; ".join(mismatches[:5])
    )



# ------------------------------------------------------------------ LF guard (acceptance A5)
def test_generated_text_files_are_lf_only():
    """Lesson D5: every text file the pipeline writes must be LF-only, never CRLF."""
    artefact = REPO_ROOT / "derived" / "funnel_demo.json"
    if not artefact.exists():
        pytest.skip("derived/funnel_demo.json has not been generated yet")
    assert b"\r" not in artefact.read_bytes(), "funnel_demo.json contains CR bytes"
    for name in (
        "scripts/gen_funnel_demo.py",
        "py/canon/transform.py",
        "py/canon/mutators.py",
    ):
        assert b"\r" not in (REPO_ROOT / name).read_bytes(), f"{name} contains CR bytes"

