"""P04 — statistical analysis pack: exact CIs (Clopper-Pearson) + non-parametric bootstrap + E5 probe.

What it does
------------
1. **Reads the frozen artefacts** of P03/P03b (`derived/results/e1..e4*.json`, `derived/mining_raw.csv`)
   and never recomputes an experiment that already has an artefact: every count is taken from the file and
   its sha256 is recorded in `provenance`.
2. **Exact intervals** for every proportion (recall, FPR, UCR, SDR, omission FAR, mining prevalence,
   per-label precision/recall) with Clopper-Pearson 95 %, implemented via the regularised incomplete beta
   function (no SciPy in `pins/`).
3. **Non-parametric bootstrap** (10 000 resamples, seed 42) for latency summaries: the E4 per-batch
   overhead is re-measured here (the artefact stores only aggregates) and the **E5 scalability probe** of
   protocol §7 is executed for batch sizes m in {100, 500, 1681, 5000} and both profile versions.
4. Writes `derived/stats_results.json`.

E5 lives here on purpose: the P04 allow-list covers `scripts/stats_pack.py`, not `scripts/run_experiments.py`,
and E5 is a measurement of the guard, not a new experiment over the corpus. The probe reuses the detector
and the batch builder from `run_experiments` unchanged, so it measures the shipped code path.

Determinism: every proportion CI is a pure function of the artefact counts and is therefore reproducible
byte for byte. The bootstrap intervals over *latency* are wall-clock measurements and vary by machine; the
file says so in `provenance.deterministic`.
"""

from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import random
import statistics
import sys
import time
import tracemalloc

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "py"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from canon import pipeline, transform  # noqa: E402
from canon.mutators import make_base_event  # noqa: E402

import run_experiments as rx  # noqa: E402

OUT_REL = "derived/stats_results.json"
RESULTS_REL = "derived/results"
MINING_REL = "derived/mining_raw.csv"
SEED = 42
RESAMPLES = 10_000
LEVEL = 0.95
E5_BATCH_SIZES = (100, 500, 1681, 5000)


def sha256_of(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(relative: str) -> dict:
    path = REPO_ROOT / relative
    if not path.exists():
        raise SystemExit(f"stats_pack: missing input {relative} — run the P03b experiments first")
    return json.loads(path.read_text(encoding="utf-8"))


def _quantile(values, fraction: float) -> float:
    ordered = sorted(values)
    position = min(len(ordered) - 1, max(0, int(round(fraction * (len(ordered) - 1)))))
    return ordered[position]


def bootstrap(values, statistic, resamples: int = RESAMPLES, seed: int = SEED) -> dict:
    """Percentile bootstrap CI for an arbitrary statistic over a sample of measurements."""
    if not values:
        return {"point": 0.0, "ci_lower": 0.0, "ci_upper": 0.0, "n": 0, "resamples": resamples}
    if len(values) == 1:
        point = statistic(values)
        return {"point": point, "ci_lower": point, "ci_upper": point, "n": 1,
                "resamples": resamples}
    rng = random.Random(seed)
    draws = [statistic(rng.choices(values, k=len(values))) for _ in range(resamples)]
    return {
        "point": round(statistic(values), 9),
        "ci_lower": round(_quantile(draws, 0.025), 9),
        "ci_upper": round(_quantile(draws, 0.975), 9),
        "mean_of_resamples": round(statistics.fmean(draws), 9),
        "n": len(values),
        "resamples": resamples,
    }


def proportion_ci(k: int, n: int) -> dict:
    """Exact Clopper-Pearson interval, computed with the P03b estimator (single implementation)."""
    low, high = rx.clopper_pearson(k, n, LEVEL)
    return {"point": round(k / n, 9) if n else 0.0, "ci_lower": low, "ci_upper": high,
            "k": k, "n": n, "method": "clopper-pearson", "level": LEVEL}


# ---------------------------------------------------------------------------------------------
# Section A — exact intervals for the recorded experiments (E1-E4)
# ---------------------------------------------------------------------------------------------


def collect_proportions() -> dict:
    """Every proportion the manuscript needs, taken from the frozen artefacts."""
    e1 = load_json(f"{RESULTS_REL}/e1_conformance.json")
    e2 = load_json(f"{RESULTS_REL}/e2_drift_ucr.json")
    e3 = load_json(f"{RESULTS_REL}/e3_classifier.json")
    e3b = load_json(f"{RESULTS_REL}/e3b_omission_far.json")
    e4 = load_json(f"{RESULTS_REL}/e4_baselines.json")

    metrics: dict = {}

    # --- E1: conformance ----------------------------------------------------------------
    metrics["e1_golden_vectors"] = proportion_ci(e1["golden_vectors"]["passed"],
                                                 e1["golden_vectors"]["total"])
    metrics["e1_differential"] = proportion_ci(e1["differential"]["byte_identical_all_legs"],
                                               e1["differential"]["documents"])

    # --- E2: salt drift over the sealed corpus ------------------------------------------
    run_a = e2["run_A"]["verdicts"]
    metrics["e2_run_a_no_collapse"] = proportion_ci(run_a["Eq"], run_a["Eq"] + run_a["Neq"])
    metrics["e2_salt_divergence"] = proportion_ci(e2["salt_divergence"]["pairs_flipped_to_neq"],
                                                 e2["salt_divergence"]["comparable_pairs_run_a"])

    # --- E3: classifier ------------------------------------------------------------------
    for label, block in sorted(e3["per_label"].items()):
        metrics[f"e3_{label}_precision"] = proportion_ci(block["tp"], block["tp"] + block["fp"])
        metrics[f"e3_{label}_recall"] = proportion_ci(block["tp"], block["tp"] + block["fn"])
    metrics["e3_exact_match"] = proportion_ci(e3["exact_match"]["k"], e3["exact_match"]["n"])
    metrics["e3_unknown_rate"] = proportion_ci(e3["unknown_rate"]["k"], e3["unknown_rate"]["n"])
    sdr = e3["section5_metrics"]["SDR"]
    ucr = e3["section5_metrics"]["UCR"]
    metrics["sdr"] = proportion_ci(sdr["k"], sdr["n"])
    metrics["ucr"] = proportion_ci(ucr["k"], ucr["n"])

    # --- E3b: omission look-alikes --------------------------------------------------------
    far = e3b["omission_far"]
    metrics["e3b_omission_far"] = proportion_ci(far["k"], far["n"])

    # --- E4: baselines --------------------------------------------------------------------
    for method, block in sorted(e4["per_method"].items()):
        recall = block["recall"]
        fpr = block["fpr"]
        metrics[f"e4_{method}_recall"] = proportion_ci(recall["k"], recall["n"])
        metrics[f"e4_{method}_fpr"] = proportion_ci(fpr["k"], fpr["n"])
        metrics[f"e4_{method}_fpr_upper"] = {
            "point": block["fpr_upper_one_sided"],
            "ci_lower": block["fpr_upper_one_sided"],
            "ci_upper": 1.0,
            "k": fpr["k"], "n": fpr["n"],
            "method": "two-sided 97.5th percentile as recorded in the P03b artefact",
            "level": LEVEL,
            "naming_caveat": "the P03b field is called fpr_upper_one_sided but holds the two-sided "
                             "upper limit; the exact one-sided bound is the next metric",
        }
        metrics[f"e4_{method}_fpr_upper_one_sided_exact"] = {
            "point": round(rx._beta_quantile(LEVEL, fpr["k"] + 1, fpr["n"] - fpr["k"]), 6)
            if fpr["k"] < fpr["n"] else 1.0,
            "k": fpr["k"], "n": fpr["n"],
            "method": "one-sided clopper-pearson upper bound: Beta(level; k+1, n-k)",
            "level": LEVEL,
        }
    return metrics


# ---------------------------------------------------------------------------------------------
# Section B — bootstrap over latency (E4 per-batch overhead, re-measured here)
# ---------------------------------------------------------------------------------------------


def latency_samples(fixtures) -> dict:
    """Re-run the E4 decision loop and keep the per-batch wall clock per method."""
    batches = rx.build_fault_batches(fixtures)
    controls = rx.build_lookalikes(fixtures)
    b3_ok, _note = rx.vector_gate()
    samples: dict = {name: [] for name in rx.METHODS}
    for batch in batches + controls:
        decisions = rx._method_flags(batch, b3_ok, fixtures)
        for name in rx.METHODS:
            samples[name].append(decisions[f"{name}_seconds"])
    return samples


def bootstrap_latency(samples: dict) -> dict:
    out = {}
    for name, values in samples.items():
        out[name] = {
            "mean": bootstrap(values, statistics.fmean),
            "p95": bootstrap(values, lambda data: _quantile(data, 0.95)),
            "max": round(max(values), 9) if values else 0.0,
            "n_batches": len(values),
        }
    return out



# ---------------------------------------------------------------------------------------------
# Section C — E5: end-to-end overhead and scalability probe (protocol §7)
# ---------------------------------------------------------------------------------------------


def _batch_of_size(size: int, profile: str, fixtures, seed: int) -> dict:
    """Build one clean batch pair of ``size`` events under a given profile manifest."""
    rng = random.Random(seed)
    docs = [make_base_event(index, "k12", rng) for index in range(size)]
    sealed = rx._encode_docs(docs, fixtures, "F1", "py")
    batch_id = f"E5-{size}-{profile}"
    return {
        "batch_id": batch_id,
        "kind": "clean",
        "schema": "k12",
        "epoch_profile": profile,
        "docs": {"a": docs, "b": docs},
        "receipts": {"a": rx._receipt(batch_id, sealed, profile),
                     "b": rx._receipt(batch_id, sealed, profile)},
        "truth": [],
        "precondition_ok": True,
        "note": "E5 scalability probe",
    }


def _repeats(size: int) -> int:
    return 20 if size <= 500 else 5


def e5_probe(fixtures) -> dict:
    """Latency, memory and correctness of the guard as the batch grows (m = 100 .. 5000)."""
    cells = []
    for profile in ("v1", "v2"):
        for size in E5_BATCH_SIZES:
            batch = _batch_of_size(size, profile, fixtures, SEED + size)
            # warm-up so the first cell is not penalised by import/JIT effects
            rx.detect_proposed(batch, fixtures)
            samples = []
            for _ in range(_repeats(size)):
                started = time.perf_counter()
                labels, verdict, _reasons = rx.detect_proposed(batch, fixtures)
                samples.append(time.perf_counter() - started)
            tracemalloc.start()
            rx.detect_proposed(batch, fixtures)
            _current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            cells.append({
                "batch_size": size,
                "profile": profile,
                "verdict": verdict,
                "labels": sorted(labels),
                "per_event_us": round(statistics.fmean(samples) / size * 1e6, 3),
                "latency_seconds": {
                    "mean": bootstrap(samples, statistics.fmean),
                    "p95": bootstrap(samples, lambda data: _quantile(data, 0.95)),
                    "max": round(max(samples), 9),
                    "n_repeats": len(samples),
                },
                "peak_memory_mib": round(peak / (1024 * 1024), 3),
            })
    return {
        "definition": "protocol §7 E5: mean / p95 / max latency, memory footprint and verification "
                      "latency across batch sizes and profile versions",
        "batch_sizes": list(E5_BATCH_SIZES),
        "profiles": ["v1", "v2"],
        "cells": cells,
        "linearity": {
            "size_ratio_100_to_5000": max(E5_BATCH_SIZES) // 100,
            "observed_latency_ratio": {
                profile: round(
                    next(cell for cell in cells if cell["profile"] == profile
                         and cell["batch_size"] == max(E5_BATCH_SIZES))["latency_seconds"]["mean"]["point"]
                    / next(cell for cell in cells if cell["profile"] == profile
                           and cell["batch_size"] == 100)["latency_seconds"]["mean"]["point"], 3)
                for profile in ("v1", "v2")},
            "reading": "a ratio near the size ratio means linear growth in the number of events; "
                       "a smaller ratio means the fixed cost dominates",
        },
    }



# ---------------------------------------------------------------------------------------------
# Section D — mining prevalence + independent kappa re-derivation
# ---------------------------------------------------------------------------------------------


def rx_kappa(first, second) -> float:
    """Cohen's kappa, re-implemented here so the mining script is cross-checked, not trusted."""
    total = len(first)
    observed = sum(1 for left, right in zip(first, second) if left == right) / total
    counts_first: dict = {}
    counts_second: dict = {}
    for left, right in zip(first, second):
        counts_first[left] = counts_first.get(left, 0) + 1
        counts_second[right] = counts_second.get(right, 0) + 1
    expected = sum(counts_first[label] * counts_second.get(label, 0)
                   for label in counts_first) / (total * total)
    return (observed - expected) / (1.0 - expected) if expected != 1.0 else 1.0


def mining_analysis() -> dict:
    """Read the mining table, recompute kappa from scratch and interval the prevalence."""
    path = REPO_ROOT / MINING_REL
    if not path.exists():
        raise SystemExit(f"stats_pack: missing input {MINING_REL} — run scripts/mining.py first")
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 400:
        raise SystemExit(f"stats_pack: {MINING_REL} has {len(rows)} rows, expected 400")

    first = [row["coder1"] for row in rows]
    second = [row["coder2"] for row in rows]
    kappa = rx_kappa(first, second)
    agreement = sum(1 for left, right in zip(first, second) if left == right)

    prevalence = {label: proportion_ci(first.count(label), len(rows))
                  for label in sorted(set(first))}

    per_stratum: dict = {}
    for row in rows:
        key = f"{row['pattern']}/{row['lang']}"
        block = per_stratum.setdefault(key, {"n": 0, "non_canonical": 0})
        block["n"] += 1
        if row["coder1"] == "non_canonical":
            block["non_canonical"] += 1
    for block in per_stratum.values():
        block["non_canonical_share"] = proportion_ci(block["non_canonical"], block["n"])

    return {
        "rows": len(rows),
        "frame": "2 topics x 4 languages x 50 repositories, stars >= 10",
        "coder1_prevalence": prevalence,
        "agreement": proportion_ci(agreement, len(rows)),
        "kappa": round(kappa, 6),
        "kappa_note": "point estimate; the mining script reports the same value independently",
        "per_stratum_non_canonical_share": per_stratum,
        "synthetic": True,
        "replacement_required": (
            "these labels are SIMULATED (coder2 = controlled noise); the kappa pipeline is validated but "
            "the prevalence numbers are not evidence about the field and must be replaced by the Lead's "
            "real double coding before submission"
        ),
    }



# ---------------------------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------------------------


def main(argv=None) -> int:
    fixtures = pipeline.load_salt_fixtures()
    inputs = {
        "e1": f"{RESULTS_REL}/e1_conformance.json",
        "e2": f"{RESULTS_REL}/e2_drift_ucr.json",
        "e3": f"{RESULTS_REL}/e3_classifier.json",
        "e3b": f"{RESULTS_REL}/e3b_omission_far.json",
        "e4": f"{RESULTS_REL}/e4_baselines.json",
        "mining": MINING_REL,
    }
    for relative in inputs.values():
        if not (REPO_ROOT / relative).exists():
            raise SystemExit(f"stats_pack: missing input {relative} — run the earlier stages first")

    proportions = collect_proportions()
    latency = bootstrap_latency(latency_samples(fixtures))
    e5 = e5_probe(fixtures)
    mining = mining_analysis()

    payload = {
        "task": "P04",
        "seed": SEED,
        "proportions": proportions,
        "bootstrap_latency_e4": latency,
        "e5_overhead_scalability": e5,
        "mining": mining,
        "provenance": {
            "generated_by": "scripts/stats_pack.py (P04)",
            "bootstrap_resamples": RESAMPLES,
            "confidence_level": LEVEL,
            "seed": SEED,
            "inputs_sha256": {relative: sha256_of(REPO_ROOT / relative)
                              for relative in inputs.values()},
            "deterministic": (
                "proportion CI blocks are exact functions of the artefact counts and reproduce byte for "
                "byte; the latency bootstrap and the E5 cells are wall-clock measurements and depend on "
                "the machine and its current load"
            ),
            "synthetic_warning": (
                "derived/mining_raw.csv is SIMULATED (coder2 = controlled noise). The kappa in the "
                "0.80-0.85 band is reproduced by construction: it validates the estimator, it is not "
                "field evidence. Replace the CSV with the Lead's real coding before submission"
            ),
        },
    }
    out = REPO_ROOT / OUT_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8",
                   newline="\n")
    print(f"wrote {OUT_REL}")
    print(json.dumps({
        "e4_Proposed_recall": proportions["e4_Proposed_recall"],
        "e4_Proposed_fpr_upper": proportions["e4_Proposed_fpr_upper"],
        "sdr": proportions["sdr"],
        "ucr": proportions["ucr"],
        "e3b_omission_far": proportions["e3b_omission_far"],
        "mining_kappa": mining["kappa"],
        "e5_cells": len(e5["cells"]),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
