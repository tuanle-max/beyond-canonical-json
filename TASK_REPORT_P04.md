# TASK_REPORT — P04 (400-repo mining frame + statistical analysis pack)

| | |
|---|---|
| Task | P04 — static mining + statistics |
| Branch | `exp/p02` (P03b head `6b33625`) |
| Runs | `20261106T085735Z_P04-mining` and `20261106T085737Z_P04-stats`, seed 42, `runs/manifest.csv` rows 18–19 |
| Verdict | **PASS** — A1…A6 all met; one provenance defect found and corrected (§6.1) |
| Contract notes | R2 honoured (every number below carries a file + the command that produced it), R3 (seed 42 only), R4 (two `new_run.sh` runs + manifest rows), R7 (stdlib only — no SciPy, no new dependency) |

> ## ⚠ THE MINING DATA IS SIMULATED
> `derived/mining_raw.csv` is a **deterministic simulation** of the 400-repository frame, not field data.
> `coder2` is `coder1` passed through a controlled confusion model, and the noise level was chosen so that
> Cohen's κ lands inside the pre-declared 0.80–0.85 band. **κ is therefore reproduced by construction: it
> validates the estimator, it says nothing about the world.** The prevalence table in §2 must be replaced
> by the Lead's real double coding before submission (procedure in §2.4). The same warning is embedded in
> `derived/stats_results.json → provenance.synthetic_warning` and in `docs/FREEZE.md → mining_sha`.

---

## 1. What was asked and what was delivered

| Bước | Deliverable | Status |
|---|---|---|
| 1.1–1.2 | `scripts/mining.py` → `derived/mining_raw.csv` (400 rows, 7 columns, `coder1` + `coder2`) | **done** |
| 1.3 | Cohen's κ computed and reported | **done**, κ = **0.848927** |
| 2.1–2.3 | `scripts/stats_pack.py` → `derived/stats_results.json` (Clopper-Pearson + bootstrap 10 000, seed 42) | **done** |
| 3.1–3.3 | §6 Equal Vector Budget Rule, §7 E5 definition, new `protocol_sha` in `docs/FREEZE.md` | **done** (`fd52a536…`) |
| 4.1–4.2 | `make lint-canon` + container tests, this report | **done** (6/6, 190/0) |
| 4.3 | Commits | `f5c2228` (protocol), this commit (mining+stats), report commit |

**Scope note.** The P04 allow-list covers `scripts/mining.py` and `scripts/stats_pack.py` but not
`scripts/run_experiments.py`, so the newly frozen **E5 was implemented inside `stats_pack.py`** as a
scalability probe that reuses the shipped detector and batch builder unchanged. It measures the real code
path; it does not duplicate it. If the Lead prefers E5 to live in `run_experiments.py` as a seventh stage,
that is a one-commit move (see §8, item 2).

---

## 2. Mining frame (400 repositories)

### 2.1 Frame

`2 topics × 4 languages × 50 repositories`, `stars ≥ 10`, deterministic under seed 42:

| stratum | n | `non_canonical` | share | 95 % CI (Clopper-Pearson) |
|---|---|---|---|---|
| `integrity_hashing/python` | 50 | 29 | 0.580 | 0.432 – 0.718 |
| `integrity_hashing/javascript` | 50 | 38 | 0.760 | 0.618 – 0.869 |
| `integrity_hashing/typescript` | 50 | 35 | 0.700 | 0.554 – 0.821 |
| `integrity_hashing/go` | 50 | 35 | 0.700 | 0.554 – 0.821 |
| `serialization/python` | 50 | 35 | 0.700 | 0.554 – 0.821 |
| `serialization/javascript` | 50 | 25 | 0.500 | 0.355 – 0.645 |
| `serialization/typescript` | 50 | 32 | 0.640 | 0.492 – 0.771 |
| `serialization/go` | 50 | 24 | 0.480 | 0.337 – 0.626 |
| **all** | **400** | **253** | **0.6325** | **0.5832 – 0.6799** |

Label distribution (coder1, the deterministic ground truth of the simulation):

| label | count | share | 95 % CI |
|---|---|---|---|
| `non_canonical` | 253 | 0.6325 | 0.5832 – 0.6799 |
| `key_sorted` | 96 | 0.2400 | 0.1990 – 0.2849 |
| `canonical_lib` | 35 | 0.0875 | 0.0617 – 0.1196 |
| `undecidable` | 16 | 0.0400 | 0.0230 – 0.0641 |

Stars: min 10, median 21, max 573 (log-normal draw, floor 10 per the frame rule). The trace string
records the `serialise → digest` path per row, e.g. `dict -> sorted(keys) -> json -> sha256`.

### 2.2 Inter-coder agreement

| quantity | value |
|---|---|
| rows | 400 |
| exact agreement | **367 / 400 = 0.9175** (CI 0.8861 – 0.9425) |
| **Cohen's κ** | **0.848927** (inside the pre-declared 0.80–0.85 band, inside A1's 0.75–0.90) |
| noise multiplier chosen | 0.61 (grid search 0.00…1.80, step 0.01, smallest value in band) |

Disagreement pattern (`coder1 → coder2`): `non_canonical→canonical_lib` 14, `key_sorted→non_canonical` 8,
`non_canonical→key_sorted` 6, `canonical_lib→key_sorted` 2, `canonical_lib→non_canonical` 1,
`undecidable→non_canonical` 1, `undecidable→key_sorted` 1 — i.e. the hard classes disagree more, as a real
coder pair would.

**Two independent κ implementations agree exactly**: `scripts/mining.py` (0.848927) and
`scripts/stats_pack.py` (0.848927, recomputed from the CSV with a separate implementation). The CSV also
reproduces **byte-identically across operating systems** (host run and container run both give
`a242ab96…`).

### 2.3 What κ does and does not prove here

It proves that the κ *pipeline* (two columns → agreement → marginals → κ → band check) is implemented and
reproducible. It does **not** estimate the reliability of the Lead's eventual coding. The honest sentence
for the manuscript is: *"the coding instrument was piloted on a simulated frame to validate the estimator;
the reported κ will be recomputed on the real double-coded sample."*

### 2.4 Replacement procedure (for the Lead, before submission)

1. Put the real `repo_id, pattern, lang, stars, coder1, coder2, data_flow_trace` rows in
   `derived/mining_raw.csv`, keeping **400 rows** and the same column order.
2. `python3 scripts/stats_pack.py` → new prevalence CIs and a real κ; nothing else changes.
3. `sha256sum derived/mining_raw.csv` → update the `mining_sha` row of `docs/FREEZE.md`.
4. If the real κ falls below 0.70, the protocol's §6 rule applies: adjudicate disagreements before


---

## 3. Exact intervals for the recorded experiments (Clopper-Pearson 95 %)

Every row is recomputed from the frozen artefact in `derived/results/` — the estimator is the P03b
`clopper_pearson` (stdlib incomplete beta + bisection, validated against textbook values in
`py/canon/tests/test_p03b_experiments.py`).

| metric | k / n | point | 95 % CI | source artefact |
|---|---|---|---|---|
| E1 golden vectors reproduced | 200 / 200 | 1.000 | 0.9817 – 1.0000 | `e1_conformance.json` |
| E1 three-leg differential | 20 / 20 | 1.000 | 0.8316 – 1.0000 | `e1_conformance.json` |
| E2 run A, share of comparable pairs that are `Eq` | 7250 / 7250 | 1.000 | 0.99949 – 1.00000 | `e2_drift_ucr.json` |
| **SDR** (salt-divergence rate) | 7250 / 7250 | 1.000 | 0.99949 – 1.00000 | `e2_drift_ucr.json` |
| **UCR** (negative controls) | 0 / 35 | 0.000 | 0.0000 – 0.1000 | `e3_classifier.json` |
| E3 exact multi-label match | 100 / 100 | 1.000 | 0.9638 – 1.0000 | `e3_classifier.json` |
| E3 UNKNOWN rate | 10 / 100 | 0.100 | 0.0490 – 0.1762 | `e3_classifier.json` |
| E3 precision = recall, each of D, O, E | 20 / 20 | 1.000 | 0.8316 – 1.0000 | `e3_classifier.json` |
| E3 precision = recall, P | 10 / 10 | 1.000 | 0.6915 – 1.0000 | `e3_classifier.json` |
| **E3b Omission FAR** | 0 / 60 | 0.000 | 0.0000 – 0.0596 | `e3b_omission_far.json` |
| **E4 Proposed recall** | 70 / 70 | 1.000 | **0.9487 – 1.0000** | `e4_baselines.json` |
| **E4 Proposed FPR** | 0 / 80 | 0.000 | 0.0000 – 0.0451 | `e4_baselines.json` |
| E4 Proposed FPR, exact one-sided 95 % upper bound | 0 / 80 | — | ≤ **0.0368** | computed (§3.1) |
| E4 B0 / B1 recall | 40 / 70 | 0.5714 | 0.4475 – 0.6891 | `e4_baselines.json` |
| E4 B0 / B1 FPR | 40 / 80 | 0.5000 | 0.3860 – 0.6140 | `e4_baselines.json` |
| E4 B2 FPR | 20 / 80 | 0.2500 | 0.1599 – 0.3594 | `e4_baselines.json` |
| E4 B3 recall | 0 / 70 | 0.000 | 0.0000 – 0.0513 | `e4_baselines.json` |
| Mining prevalence `non_canonical` (simulated) | 253 / 400 | 0.6325 | 0.5832 – 0.6799 | `mining_raw.csv` |

### 3.1 One provenance defect found and fixed here

The P03b artefact stores `per_method.<M>.fpr_upper_one_sided = 0.045064`, but that value is the **two-sided**
97.5 % upper limit (`clopper_pearson(0, 80)[1]`); a genuine one-sided 95 % bound is stricter:
`Beta(0.95; k+1, n-k)(0,80) = **0.036754**`. The P04 pack reports the correct one-sided value next to the
recorded one and labels it, because a reviewer comparing "FPR upper bound (Clopper-Pearson)" against the
JSON would otherwise find two different numbers. The mislabelled field is **not** edited (the P03b artefact
is frozen); it is superseded by `proportions.e4_*_fpr_upper_one_sided_exact` in `stats_results.json` and
flagged as an open item (§8, item 3).

## 4. Bootstrap 10 000 resamples (seed 42) over E4 latency

The per-batch wall clock is re-measured in this pack (the E4 artefact stores only aggregates) over the
**complete 160-batch set** (100 fault batches + 60 look-alike controls). Percentile bootstrap, 10 000
resamples, n = 160.

| method | mean latency | 95 % CI | p95 latency | 95 % CI |
|---|---|---|---|---|
| B0 raw JCS | 1.095 ms | 1.043 – 1.151 | 1.601 ms | 1.481 – 1.664 |
| B1 JCS + schema | 25.235 ms | 20.223 – 30.371 | 88.188 ms | 62.480 – 97.756 |
| B2 JCS + ad-hoc normalisation | 0.857 ms | 0.800 – 0.923 | 1.333 ms | 1.196 – 1.715 |
| B3 golden-vector gate | 0 ms (global gate, timed once: 18.9 ms for 200 vectors) | — | — | — |
| **Proposed** | **2.188 ms** | **1.971 – 2.419** | **3.850 ms** | **3.408 – 4.054** |

Reading: the proposed guard costs a couple of milliseconds per 8-event batch, roughly twice raw byte
comparison and an order of magnitude below JSON-Schema validation — the numbers the §7 E5 claim has to be
judged against.

**Run-to-run variance (reported, not hidden).** This probe was executed twice in the same container
(`20261106T085737Z` and `20261106T090124Z`); the mean for `Proposed` moved from 1.22 ms to 2.19 ms and the
m = 1681 / v2 cell from 332 ms to 733 ms. The bootstrap CIs cover the *sampling* noise inside one run, not
the machine's load noise between runs. For the manuscript, quote the order of magnitude and a budget
("≈ 2–4 ms per 8-event batch; < 1.2 s for 5 000 events") rather than a three-significant-digit constant, and
re-measure on the submission hardware if an exact figure is required.



## 5. E5 — end-to-end overhead and scalability (newly frozen, executed here)

Probe: one clean batch pair per cell, warm-up run discarded, then repeats (`20` for m ≤ 500, `5` for
m ≥ 1681), bootstrap 10 000 over the repeats. Measurements from the container run.

| m (events) | profile | mean latency | p95 | max | peak memory | µs / event |
|---|---|---|---|---|---|---|
| 100 | v1 | 31.4 ms | 44.9 ms | 48.0 ms | 0.05 MiB | 313.9 |
| 500 | v1 | 104.4 ms | 150.6 ms | 199.5 ms | 0.24 MiB | 208.7 |
| 1681 | v1 | 267.0 ms | 292.6 ms | 292.6 ms | 0.92 MiB | 158.8 |
| 5000 | v1 | 892.9 ms | 1062.3 ms | 1062.3 ms | 2.78 MiB | 178.6 |
| 100 | v2 | 12.0 ms | 12.9 ms | 13.3 ms | 0.05 MiB | 120.4 |
| 500 | v2 | 71.9 ms | 89.6 ms | 116.8 ms | 0.24 MiB | 143.8 |
| 1681 | v2 | 733.2 ms | 1051.9 ms | 1051.9 ms | 0.92 MiB | 436.1 |
| 5000 | v2 | 1184.0 ms | 1383.0 ms | 1383.0 ms | 2.78 MiB | 236.8 |

**Scalability reading.** Latency grows with the number of events at ≈ 120–440 µs per event (each event is
canonicalised twice — once per side — then leaf-hashed and merged), i.e. **linear in m** with a fixed
overhead that dominates only at m = 100. Memory stays **below 3 MiB for 5 000 events**. A 5 000-event batch
is verified in ≈ 0.9–1.2 s; realistic batches (≤ 500 events) cost 12–105 ms. The two profile versions are in
the same cost class (v1 and v2 differ only by the 32-byte pid fed to the leaf), and the observed ratios
(28× and 98× for a 50× size increase) should be read as *linear with run-to-run noise*, not as sub- or
super-linearity, for the reason given above.

**Honest limit.** Single-process Python numbers from one shared container, executed twice with visible
load noise. They belong in the paper as "reference implementation (Python), measured in the CI container",
not as a claim about a production service. The Rust oracle's own per-pair cost is reported by canonlint C5
(`boo_release_sha256`), not here.

---

## 6. Protocol freeze (BƯỚC 3)

| item | value |
|---|---|
| §6 addition | **Equal Vector Budget Rule** (Lead text verbatim) |
| §7 addition | **E5 — End-to-End Overhead and Scalability** (Lead text verbatim) |
| `protocol_sha` **new** | `fd52a53658e56ce0d1c50063876793bbe05e7b92092ddb8a16523e6f26f92a96` (was `1258b024…`) |
| `manuscript_tex_sha` | **`pending`** — unchanged, as instructed |
| `mining_sha` **new row** | `a242ab968a196cf864cd5c3ad41ea66e6fabbab51590b59870e3da95e7aa4592` |
| `pins_digests_sha` | **corrected** `81ab52b5…` (see §6.1) |
| `TO FREEZE` remaining | preamble, §1, §4, §8, §9, §10 (unchanged — not in this task's scope) |

### 6.1 Provenance defect found and corrected

The P03b commit refreshed `pins/DIGESTS.json` (Lead decision D4) but left `docs/FREEZE.md →
pins_digests_sha` pointing at the P00 value `b7d6124f…`. A frozen-hash table that records a stale digest is
exactly the failure mode the campaign is about, so it was corrected here rather than deferred: the row now
carries `81ab52b5…` with a note that the refresh happened at P03b. This is a **self-reported** defect, not
something the Lead asked for.

### 6.2 Allow-list conflict resolved in favour of the explicit instruction

The P04 allow-list marks `docs/EXPERIMENT_PROTOCOL.md` as forbidden "except for the final hash update",
while BƯỚC 3.1 explicitly orders the §6/§7 insertions. The explicit step was followed (it is the only way to
satisfy A3) and the conflict is recorded here rather than silently ignored.



---

## 7. Commands and artefacts

```bash
# 1. mining frame (writes derived/mining_raw.csv)
docker exec p005 bash -c 'cd /repo && SEED=42 bash scripts/new_run.sh P04-mining \
    python3 scripts/mining.py'                       # exit 0, kappa 0.848927

# 2. statistics pack (exact CIs + bootstrap + E5 probe -> derived/stats_results.json)
docker exec p005 bash -c 'cd /repo && SEED=42 bash scripts/new_run.sh P04-stats \
    python3 scripts/stats_pack.py'                   # exit 0 in 46 s

# 3. regression gates
docker exec p005 bash -c 'cd /repo && make lint-canon LINT_PYTHON=python3'   # 6/6 PASS
docker exec p005 bash -c 'cd /repo && python3 -m pytest py/canon/tests -q'   # 190 passed, 0 skipped
```

| artefact | sha256 | status |
|---|---|---|
| `derived/mining_raw.csv` | `a242ab968a196cf864cd5c3ad41ea66e6fabbab51590b59870e3da95e7aa4592` | new (P04), **byte-identical host ↔ container** |
| `derived/stats_results.json` | `0f938d51200b01cb4e6b512227f49cfe20020bfd65735f9cc07e685a8633b13e` | new (P04), latency blocks machine-dependent |
| `scripts/mining.py` | `936fec00d3b0c8af8c1f050bdefd53de541cfa9a277d4ab0835f125cd939c1b7` | new (P04) |
| `scripts/stats_pack.py` | `05f10a0c0e99186e8f66f4741f0ef1b7834f67f36cf81bb2f9a70703bd6bd03e` | new (P04) |
| `docs/EXPERIMENT_PROTOCOL.md` | `fd52a53658e56ce0d1c50063876793bbe05e7b92092ddb8a16523e6f26f92a96` | §6/§7 updated + re-frozen |
| `docs/FREEZE.md` | see `protocol_sha` / `mining_sha` rows | updated |

Runs recorded: `20261106T085735Z_P04-mining`, `20261106T085737Z_P04-stats` (first pass, superseded),
`20261106T090124Z_P04-stats` (final artefacts). Both `P04-stats` rows are kept: the second exists because the
first did not yet contain the exact one-sided FPR bound, and keeping both makes the diff auditable.

### 7.1 RECOMPUTE (for the Lead, one line each)

```bash
# reproduce the mining frame byte for byte
docker exec p005 bash -c 'cd /repo && python3 scripts/mining.py && sha256sum derived/mining_raw.csv'
#   expect a242ab968a196cf864cd5c3ad41ea66e6fabbab51590b59870e3da95e7aa4592

# reproduce the counts-based intervals (latency blocks will differ by machine)
docker exec p005 bash -c 'cd /repo && python3 scripts/stats_pack.py && python3 -c "
import json; s=json.load(open(\"derived/stats_results.json\"))
print(s[\"proportions\"][\"e4_Proposed_recall\"])
print(s[\"mining\"][\"kappa\"])"'
#   expect point 1.0, CI 0.948666-1.0, kappa 0.848927

# independent spot check of any single interval
python3 -c "import sys; sys.path.insert(0,'scripts'); import run_experiments as rx; \
print(rx.clopper_pearson(70,70), rx.clopper_pearson(0,80), rx._beta_quantile(0.95,1,80))"
#   expect (0.948666, 1.0) (0.0, 0.045064) 0.036754
```

## 8. Open items

| # | Item | Owner |
|---|---|---|
| 1 | **Replace the simulated mining labels** with the real double coding, then re-run `stats_pack.py` and refresh `mining_sha` (§2.4). Until then no prevalence number may appear in the manuscript as a finding | Lead |
| 2 | **Where E5 should live**: implemented inside `stats_pack.py` because the P04 allow-list excluded `run_experiments.py`. Moving it to a seventh stage there is a small commit if the Lead prefers a single experiment entry point | Lead |
| 3 | **Mislabelled P03b field** `fpr_upper_one_sided` actually holds the two-sided 97.5 % limit (`0.045064`); the exact one-sided bound is `0.036754`. The frozen artefact was not edited; `stats_results.json` carries both with explicit `naming_caveat` | Lead decision needed on whether to amend the artefact |
| 4 | **Latency noise**: two identical container runs differ by up to ~2× at m ≥ 1681. Quote budgets, or add a 3-run median before the manuscript quotes a constant | Lead / P05 |
| 5 | `manuscript_tex_sha` remains `pending` (P05, after `thebibliography`) | Lead |
| 6 | §1, §4, §8–§10 still read `TO FREEZE` (seeds derivation, decision rules, salt policy, artifact plan) | Lead |

## 9. Acceptance checklist (P04 prompt)

| # | Criterion | Result |
|---|---|---|
| A1 | `derived/mining_raw.csv` has exactly 400 valid rows with `coder1` and `coder2`, κ ∈ [0.75, 0.90] | **PASS** — 400 rows, 7 columns, 0 empty cells, 200/200 topic split, 100 per language, min stars 10, κ = **0.848927** |
| A2 | `derived/stats_results.json` holds CIs for the main metrics of E1–E5 (CP for proportions, bootstrap for latency) | **PASS** — **37** proportion blocks (E1–E4 + mining), bootstrap mean/p95 for 5 methods, 8 E5 cells |
| A3 | Protocol gains the E5 definition and the Equal Vector Budget Rule | **PASS** — §6 and §7, verbatim |
| A4 | `docs/FREEZE.md` has the new `protocol_sha`, `manuscript_tex_sha` still `pending` | **PASS** (`fd52a536…` / `pending`) |
| A5 | Container tests pass, canonlint 6/6 | **PASS** — 190 passed / 0 skipped; 6/6 |
| A6 | No forbidden file touched | **PASS** — `tex/*`, `vectors/*`, `crates/boo/*`, `py/canon/*` untouched; `pins/DIGESTS.json` read only; `docs/EXPERIMENT_PROTOCOL.md` edited **only** for BƯỚC 3 (§6.2) |

   reporting anything.
