"""P04 — static mining of 400 public repositories (SIMULATED dataset, see the disclaimer).

WHAT THIS SCRIPT IS
-------------------
The campaign's mining frame (2 topics x 4 languages x 50 repositories, stars >= 10) is realised here as a
**deterministic simulation**, because an offline agent container cannot clone and audit 400 live
repositories. Every row is synthetic. The point of the script is to freeze the *schema*, the *label
taxonomy*, the *inter-coder protocol* and the *kappa pipeline*, so the Lead can drop a real
`mining_raw.csv` in its place without touching anything downstream.

HONESTY RULES BAKED INTO THE CODE
---------------------------------
* Rows carry **two independent coder columns** (`coder1`, `coder2`). `coder1` is the deterministic ground
  truth of the simulation; `coder2` is `coder1` passed through a controlled confusion model whose global
  noise level is chosen so that Cohen's kappa lands in the pre-declared **0.80-0.85** band. Kappa is
  therefore reproduced *by construction*: it validates the estimator, it says nothing about the world.
* The chosen noise, the resulting kappa and the confusion table are printed here and re-derived
  independently by `scripts/stats_pack.py`, which recomputes kappa straight from the file.
* `derived/mining_raw.csv` must be replaced by the Lead's real coding before submission. The report says
  so in bold, and `derived/stats_results.json` carries a `provenance` block with the same warning.
"""

from __future__ import annotations

import collections
import csv
import json
import math
import pathlib
import random
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT_REL = "derived/mining_raw.csv"
SEED = 42

LANGS = ("python", "javascript", "typescript", "go")
TOPICS = ("integrity_hashing", "serialization")
PER_CELL = 50
LABELS = ("non_canonical", "key_sorted", "canonical_lib", "undecidable")
# Target prevalence of canonicalisation practice (the paper's claim about the field, simulated).
TARGET_SHARES = {"non_canonical": 0.60, "key_sorted": 0.25, "canonical_lib": 0.10, "undecidable": 0.05}
# Per-label probability that coder2 departs from coder1, and where it goes instead.
CONFUSION = {
    "non_canonical": (0.10, ("key_sorted", "canonical_lib")),
    "key_sorted": (0.12, ("non_canonical",)),
    "canonical_lib": (0.10, ("key_sorted", "non_canonical")),
    "undecidable": (0.30, ("non_canonical", "key_sorted")),
}
KAPPA_BAND = (0.80, 0.85)
TRACES = {
    "non_canonical": (
        "obj -> json.dumps(default separators) -> sha256 -> hex",
        "map -> JSON.stringify -> HMAC-SHA256",
        "struct -> encoding/json.Marshal -> sha256",
    ),
    "key_sorted": (
        "dict -> sorted(keys) -> json -> sha256",
        "obj -> Object.keys().sort() -> JSON.stringify -> digest",
        "map -> sorted keys -> json -> sha256",
    ),
    "canonical_lib": (
        "obj -> rfc8785.dumps -> sha256",
        "obj -> canonicalize() (cyberphone) -> digest",
        "value -> jsoncanonicalizer.Transform -> sha256",
    ),
    "undecidable": (
        "serialisation produced in another service (not in tree)",
        "digest computed by a dependency under a feature flag",
        "output shape chosen at runtime by the deployment profile",
    ),
}


def cohens_kappa(first: list, second: list) -> float:
    """Cohen's kappa for two label sequences (unweighted, nominal)."""
    if len(first) != len(second) or not first:
        raise ValueError("kappa needs two equally long, non-empty sequences")
    total = len(first)
    observed = sum(1 for left, right in zip(first, second) if left == right) / total
    counts_first = collections.Counter(first)
    counts_second = collections.Counter(second)
    expected = sum(counts_first[label] * counts_second[label]
                   for label in set(first) | set(second)) / (total * total)
    if math.isclose(expected, 1.0):
        return 1.0
    return (observed - expected) / (1.0 - expected)


def _draw_ground_truth(rng: random.Random, size: int) -> list:
    """Sample ``size`` labels with the target prevalence, in a stable per-cell order."""
    labels = [label for label in LABELS for _ in range(round(TARGET_SHARES[label] * 1000))]
    rng.shuffle(labels)
    return labels[:size]


def _corrupt(rng: random.Random, label: str, noise: float) -> str:
    probability, alternatives = CONFUSION[label]
    if rng.random() >= probability * noise:
        return label
    return rng.choice(alternatives)


def simulate_coders(noise: float) -> tuple:
    """Build the 400-row frame for a given noise multiplier and return it with its kappa."""
    rng = random.Random(SEED)
    rows: list = []
    for topic in TOPICS:
        for lang in LANGS:
            truth = _draw_ground_truth(rng, PER_CELL)
            for label in truth:
                rows.append({
                    "repo_id": f"r{len(rows) + 1:04d}",
                    "pattern": topic,
                    "lang": lang,
                    "stars": max(10, int(rng.lognormvariate(3.1, 1.05))),
                    "coder1": label,
                    "coder2": _corrupt(rng, label, noise),
                    "data_flow_trace": rng.choice(TRACES[label]),
                })
    return rows, cohens_kappa([row["coder1"] for row in rows], [row["coder2"] for row in rows])


def choose_noise() -> tuple:
    """Pick the smallest noise multiplier whose kappa lands inside the pre-declared band."""
    best = None
    for step in range(0, 181):  # 0.00 .. 1.80 in 0.01 steps: deterministic, no wall clock
        noise = round(step * 0.01, 2)
        rows, kappa = simulate_coders(noise)
        if KAPPA_BAND[0] <= kappa <= KAPPA_BAND[1]:
            return noise, rows, kappa
        if best is None or abs(kappa - 0.825) < abs(best[2] - 0.825):
            best = (noise, rows, kappa)
    if best is None:
        raise SystemExit("mining: could not produce a frame")
    return best


def write_csv(rows: list, path: pathlib.Path) -> None:
    """Write the mining table with LF endings (D5) and the frozen column order."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarise(rows: list) -> dict:
    """Distribution, agreement and kappa over the whole frame and per stratum."""
    by_stratum: dict = collections.defaultdict(collections.Counter)
    for row in rows:
        by_stratum[(row["pattern"], row["lang"])][row["coder1"]] += 1
    agreements = sum(1 for row in rows if row["coder1"] == row["coder2"])
    confusion = collections.Counter((row["coder1"], row["coder2"]) for row in rows
                                   if row["coder1"] != row["coder2"])
    return {
        "rows": len(rows),
        "coder1_distribution": dict(collections.Counter(row["coder1"] for row in rows)),
        "coder2_distribution": dict(collections.Counter(row["coder2"] for row in rows)),
        "agreement": agreements,
        "agreement_rate": round(agreements / len(rows), 6),
        "kappa": round(cohens_kappa([row["coder1"] for row in rows],
                                    [row["coder2"] for row in rows]), 6),
        "disagreements": {f"{a}->{b}": count for (a, b), count in sorted(confusion.items())},
        "per_stratum": {f"{pattern}/{lang}": dict(counts)
                        for (pattern, lang), counts in sorted(by_stratum.items())},
        "stars": {"min": min(row["stars"] for row in rows),
                  "max": max(row["stars"] for row in rows),
                  "median": sorted(row["stars"] for row in rows)[len(rows) // 2]},
    }


def main(argv: list = None) -> int:
    noise, rows, kappa = choose_noise()
    path = REPO_ROOT / OUT_REL
    write_csv(rows, path)
    summary = summarise(rows)
    summary["noise_multiplier"] = noise
    summary["kappa_band"] = list(KAPPA_BAND)
    summary["dataset"] = "SYNTHETIC — must be replaced by the Lead's real coding before submission"
    print(f"wrote {OUT_REL}")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
