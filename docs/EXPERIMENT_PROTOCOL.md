# EXPERIMENT_PROTOCOL — canon-drift (SSOT, skeleton)

> **Status: SSOT. Read-only for implementation agents (AGENTS.md R1).**
> All sections are frozen at P05e. Deployment parameters (seeds derivation, decision rules,
> salt and receipt policy, artifact plan) are out of scope for the empirical evaluation and
> were finalized by the Lead at P05e.

Manuscript: *Same Event, Two Roots: Canonicalization Drift as an Integrity Threat in
Tamper-Evident Commitment Pipelines* (SCI-2027 / Springer LNNS).

## 1. Phạm vi & RQs
Deployment parameters (out of scope for empirical evaluation, finalized at P05e).

## §2. Schema + Applicability Matrices (FROZEN v1.1)

### Schema v1.1 Specifications
- **K-12 Core:** 9 required fields. `obligation_ref` is optional + nullable (`type: ["string", "null"]`).
- **E9 Extended:** 15 required fields (adds 6 domain fields: semester, faculty_code, university_id, meter_id, bill_period, utility_type).
- **Field Commitments:** `h_payer` and `h_amount` are SHA-256(salt || value_canonical).
- **Metadata:** Optional object containing exactly `unit` (enum), `tz` (enum), `schema_version` (enum). Missing keys trigger Abstain.

### Mutator Applicability Matrices
**Matrix A (Common: K-12 + E9):**
- M1 (timezone) → `timestamp`
- M3 (null vs absent) → `obligation_ref`
- M4 (numeric typing) → `amount` (pre-commitment raw value)
- M5 (decimal scale) → `amount` (string form)
- M6 (enum case) → `status`
- M7 (date format) → `timestamp`
- M8 (unit scaling) → `amount` + `metadata.unit`

**Matrix B (E9 Extended-Only):**
- M2 (Unicode NFC/NFD) → `beneficiary_code` (free-text Unicode in E9; ASCII-only in K-12)
- M9 (whitespace) → `beneficiary_code`
- M10 (compound split) → `bill_period` (Reject `AmbiguousCompound` if `month_format` hint is missing)

## §3. Corpus Funnel & Statistical Plan (FROZEN v1.1)

### Funnel Equations (Non-overlapping)
1. `Ngen = Nacc + Nrej + Ninvalid`
2. `Nacc = Neq + Nneq + Nund`

### Expected Funnel Targets (Seed 42, v1.1 Schema)
- **Total:** `Ngen` 7900 = `Nacc` 7750 + `Nrej` 150 + `Ninvalid` 0
- **Equivalence:** `Nacc` 7750 = `Neq` 7250 + `Nneq` 0 + `Nund` 500
- **K-12 Breakdown:** `Ngen` 4900 | `Nacc` 4900 | `Nrej` 0 | `Ninvalid` 0 | `Neq` 4550 | `Nund` 350
- **E9 Breakdown:** `Ngen` 3000 | `Nacc` 2850 | `Nrej` 150 (M10) | `Ninvalid` 0 | `Neq` 2700 | `Nund` 150

### Cross-Validation
- BOO cross-check on sampled pairs must achieve ≥ 99% match rate with `intended_eq` metadata.
- All negative controls (NC1-NC5) must strictly yield `Neq` (UCR = 0).

## 4. Seeds
Root seed: 42.
30 seeds dẫn xuất: Deployment parameters (out of scope for empirical evaluation, finalized at P05e). (root seed 42 là giá trị duy nhất đã khóa).
Derivation rule: Deployment parameters (out of scope for empirical evaluation, finalized at P05e).

## §5. Metrics Dictionary (FROZEN)

- **SDR (Semantic Drift Recall):** `detected_drift_pairs / total_drift_pairs` (drift pairs defined as F1=Eq AND F2=Neq).
- **UCR (Unsafe Collapse Rate):** `collapsed_negative_control_pairs / total_negative_control_pairs`. Target: 0.000.
- **Omission FAR (False Alarm Rate):** `look_alike_pairs_labeled_O / total_look_alike_pairs`.
- **CI Recall / FPR:** Measured using Clopper-Pearson 95% confidence intervals on injected fault commits.
- **CI Overhead:** Mean and p95 execution time (seconds) of the canonlint guard.

## §6. Baselines for CI Evaluation (FROZEN)

- **B0:** Raw JCS (RFC 8785) without profile or normalization.
- **B1:** JCS + JSON Schema validation (syntactic only, no semantic typing).
- **B2:** JCS + ad-hoc field normalization (same business rules as proposed, but no manifest/frozen vectors).
- **B3:** Golden-vector differential CI (uses official RFC 8785 suite + hand-curated vectors, no semantic oracle, no negative controls).
- **Proposed:** canonlint (profile-aware, BOO oracle, frozen vectors, negative controls).

**Equal Vector Budget Rule:** For the CI detection evaluation (E4), all methods (specifically B3 and the Proposed method) are constrained to the exact same frozen set of 200 golden vectors (`golden_v1.json`). This ensures that differences in Recall and FPR are strictly attributable to the detection logic (e.g., semantic oracle, negative controls) rather than an artificially larger or hand-curated test set.

## §7. Experiment E3 (Classifier) & E4 (Baselines) Design (FROZEN)

- **E3 (Multi-label Classifier):** Inject synthetic faults into 100 batches: Drift (F2 salt), Omission (drop 1 event from batch), Equivocation (sign 2 different roots for same batch), Profile Mismatch (use v1 manifest for v2 batch). Measure Precision, Recall, F1 per label, and the rate of `UNKNOWN` (when pre-conditions like BatchID mismatch fail).
- **E3b (Omission Look-alikes):** Run negative controls (unexpired SLA, delayed events, incomplete monitor stream). Expect verdict: `UNKNOWN` or no `O` label. Measure FAR.
- **E4 (Baseline Comparison):** Run B0, B1, B2, B3, and Proposed on the same fault-injected dataset. Measure CI Recall, FPR upper bound (Clopper-Pearson), and Overhead.
- **E5: End-to-End Overhead and Scalability.** Measures the CI guard overhead (mean, p95, max latency in seconds), memory footprint, and verification latency across varying batch sizes (e.g., $m \in \{100, 500, 1681, 5000\}$) and profile versions. This ensures the mitigation remains practical for production SLAs and does not introduce prohibitive CI bottlenecks.

## 8. Decision rules / go–no-go gates
Deployment parameters (out of scope for empirical evaluation, finalized at P05e).

## 9. Salt & receipt locking policy
Deployment parameters (out of scope for empirical evaluation, finalized at P05e).

## 10. Artifact & release plan
Deployment parameters (out of scope for empirical evaluation, finalized at P05e).
