"""P03b tests: the E3/E3b/E4 machinery must be verifiable without the oracle.

* **Clopper-Pearson** — checked against textbook values (0/10, 10/10, 5/10) so the intervals in
  `derived/results/e4_baselines.json` can be trusted on a machine without SciPy.
* **fault dataset** — the plan of §7 is realised exactly (100 batches, 4 families + controls; 60
  look-alikes).
* **label separation** — `detect_proposed` must return the injected label, and only that label, for a
  clean batch, a drift batch and an omission batch. No oracle, no container: these are pure functions of
  the frozen primitives.
"""

from __future__ import annotations

import pathlib
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "py"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from canon import pipeline  # noqa: E402

import run_experiments as rx  # noqa: E402


@pytest.fixture(scope="module")
def fixtures() -> dict:
    return pipeline.load_salt_fixtures()


@pytest.mark.parametrize(
    ("k", "n", "low", "high"),
    [(0, 10, 0.0, 0.3085), (10, 10, 0.6915, 1.0), (5, 10, 0.1871, 0.8129)],
)
def test_clopper_pearson_matches_textbook_values(k, n, low, high):
    observed_low, observed_high = rx.clopper_pearson(k, n)
    assert observed_low == pytest.approx(low, abs=1e-4)
    assert observed_high == pytest.approx(high, abs=1e-4)


def test_clopper_pearson_is_zero_width_on_an_empty_sample():
    assert rx.clopper_pearson(0, 0) == (0.0, 0.0)


def test_fault_dataset_realises_the_frozen_plan(fixtures):
    batches = rx.build_fault_batches(fixtures)
    assert len(batches) == 100
    kinds = {}
    for batch in batches:
        kinds[batch["kind"]] = kinds.get(batch["kind"], 0) + 1
    assert kinds == {"clean": 20, "drift": 20, "omission": 20, "equivocation": 20,
                     "profile": 10, "precondition": 10}
    assert rx.LOOKALIKE_PLAN == (("unexpired_sla", 20), ("delayed_event", 20),
                                 ("incomplete_stream", 20))
    assert len(rx.build_lookalikes(fixtures)) == 60


def test_clean_batch_raises_no_label(fixtures):
    batch = next(item for item in rx.build_fault_batches(fixtures) if item["kind"] == "clean")
    labels, verdict, _reasons = rx.detect_proposed(batch, fixtures)
    assert labels == set()
    assert verdict == "Eq"


def test_drift_batch_is_labelled_D_and_not_E(fixtures):
    batch = next(item for item in rx.build_fault_batches(fixtures) if item["kind"] == "drift")
    labels, verdict, _reasons = rx.detect_proposed(batch, fixtures)
    assert labels == {"D"}
    assert verdict == "Neq"


def test_omission_batch_is_labelled_O_and_not_E(fixtures):
    batch = next(item for item in rx.build_fault_batches(fixtures) if item["kind"] == "omission")
    labels, _verdict, _reasons = rx.detect_proposed(batch, fixtures)
    assert labels == {"O"}


def test_precondition_failure_abstains(fixtures):
    batch = next(item for item in rx.build_fault_batches(fixtures) if item["kind"] == "precondition")
    labels, verdict, _reasons = rx.detect_proposed(batch, fixtures)
    assert labels == set()
    assert verdict == "UNKNOWN"
