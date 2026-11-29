# Artifact map — paper object → files

Every claim in the manuscript that carries a number is listed here with the file(s) that
support it and the check that recomputes it. `C..` refers to `scripts/verify_claims.py`.

## Tables

| Table (label) | Claim | Files | Check |
|---|---|---|---|
| `tab:related` (I) | related-work scope | no data dependency | — |
| `tab:notation` (II) | notation | `paper/…paper.tex` only | — |
| `tab:contract` (III) | K-v2 effective rules | `engines/*/NORMATIVE_CONTRACT.R4.md`, `FIELD_SEMANTICS.csv`, `ERROR_TAXONOMY.yaml`, `SUPPORTED_CURRENCY_SCALE_REGISTRY.json` | — |
| `tab:classes` (IV) | evidence class per cohort | `corpora/`, `results/phase_records/` | — |
| `tab:scope` (V) | design and scope of inference | `experiments/v19/…` frozen design records (P00–P02) | — |
| `tab:regression` (VI) | 630/630 admission, 630/630 reason, 600/600 canonical; 31/31, 71/71, 21/21 | `corpora/e1/`, `corpora/e2/`, `corpora/e3/`, `corpora/e3a/`, `expected/e1/`, `expected/comparisons/` | C03, C04, C05, C06 |
| `tab:batch` (VII) | 18 batches; 131 leaves, 114 internal nodes, 18 roots per path; 262/228/36 across paths | `corpora/e4_batches/` (18 descriptors), `expected/e4_batches/` (18 outputs + expected roots), `expected/e4_batches/P03_E4_METRICS.json` | C07 |
| `tab:guards` (VIII) | per-arm correct/unsafe/benign: 45/55/40, 75/25/40, 55/45/40, 85/15/40; 34 record, 6 batch; C-bounds 39–45, 69–75, 49–55, 79–85 | `results/tables/derived_p04_summary.json`, `P04_EXACT_OBJECTIVE_REPORT.json`, `p04_results.json`, `R1B_P04_RECONCILIATION.json`, `derived_go_p04_reconciliation.json`, `evidence/p04_prereg*/`, `evidence/r1c_closure/{p04,p04_corrective,qa}.json`, `evidence/r1c_closure/{p04,p04_corrective,qa}.json` | archival (see note) |
| `tab:guardgroups` (IX) | fault-family breakdown, 25 units per arm and backend | `evidence/p05_*_hist/`, `results/tables/p05_results.json`, `derived_p05_summary.json` | archival (see note) |
| `tab:trust` (X) | trusted-reference evaluation: 15/40 → 40/40, 78/78 states, 400/400 fields | `results/tables/derived_p05_states_verification.json`, `R1B_P05_RECONCILIATION.json`, `evidence/p05_r2b_hist/`, `evidence/r1c_closure/WP1_STATUS.json` (state 78/78, fields 400/400), `evidence/r1c_closure/P04_EXACT_OBJECTIVE_REPORT_V2.json` (corrective 236/236), `evidence/r1c_closure/WP1_STATUS.json` (state 78/78, fields 400/400), `evidence/r1c_closure/P04_EXACT_OBJECTIVE_REPORT_V2.json` (corrective 236/236) | archival (see note) |
| `tab:lessons` (XI) | failure mechanisms | narrative, backed by `expected/attribution/` | C12 |
| `tab:claims` (XII) | what the evidence establishes | summary of the rows above | all |

**Note on "archival".** The guard and authorization ablations were run under a shared Python
orchestration over both backends and are reported by the paper as historical evidence. This
artifact ships their measured outputs and the reconciliation reports; it does not re-run them.
Every number in those rows is present in `results/tables/`, and the reconciliation chain
(`R1B_*_RECONCILIATION.json`) is what the shipped verifiers recompute.

## Figures

| Figure | Content | Files |
|---|---|---|
| Fig. 1 | architecture / trust boundary | `paper/…paper.tex` (TikZ) |
| Fig. 2 | eight-stage taxonomy | `expected/attribution/STAGE_ATTRIBUTION_RESULTS.jsonl`, `…METRICS.json`, `…FAILURE_REGISTER.json` |
| Fig. 3 | verification roles | `closure/`, `corpora/kat/` |
| Fig. 4 | guard + authorization outcomes | `results/tables/derived_p04_summary.json`, `derived_p05_summary.json` |

## Sections that carry numbers

| Section | Numbers | Files | Check |
|---|---|---|---|
| §Implementations and Corpora | 630, 600, 330, 31, 71, 21, 18, 5, 10 | `corpora/**` | C03–C09 |
| §RQ1 Representation and Construction Sensitivity | agreement rates, KAT | `expected/`, `corpora/kat/` | C03, C09 |
| §RQ2 Frozen-Corpus Regression Conformance | 630/630, 600/600, 1,576, 788, 662, 126 | `corpora/e1/`, `evidence/…GATE05A…zip`, `results/tables/R1B_RECORD_RECONCILIATION.json` | C03, C11 |
| §RQ3 Commitment Reconstruction and Completeness | 236/236, 18/18, pid/cdig sensitivity | `results/tables/`, `expected/e4_batches/` | C07 |
| §RQ3 Incremental Execution Assurance | 5 controls, 10/10 | `corpora/membership/`, `expected/membership/` | C08 |
| §RQ3 Authenticated Reference Assurance | 10 vectors, 28 leaves, 19 nodes, 10/10 | `corpora/kat/` | C09 |
| §Stage Attribution | 9/11 matched, 2 mismatched | `expected/attribution/` | C12 |
| §Comparison with a Strong Conventional Pipeline | 630/630, 600/600, 139/158, 134/158 | `corpora/comparator/`, `results/tables/R1B_COMPARATOR_RECONCILIATION.json` | C10 |
| §Evolution of the Semantic Contract | K-v1 → K-v2 identity | `engines/*/{semantic,construction}_manifest_*.json`, `results/phase_records/P02/` | — |
| §Data Availability | repository, artifact scope | this directory | C01, C02 |

## Where to look for a specific number

```bash
# find every shipped file that contains a literal number
grep -rl "1,576" corpora expected results | head

# the derived table behind Table VIII
python -m json.tool results/tables/derived_p04_summary.json

# the reconciliation report behind 1,324 / 252
python -m json.tool results/tables/R1B_RECORD_RECONCILIATION.json
```
