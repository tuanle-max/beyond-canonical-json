# EXPERIMENT_PROTOCOL — canon-drift (SSOT, skeleton)

> **Status: SSOT. Read-only for implementation agents (AGENTS.md R1).**
> Sections that are not locked yet carry `TO FREEZE @P00/P01`. No agent may fill a
> `TO FREEZE` slot; ambiguity goes to `docs/CHANGE_REQUEST.md` and the Lead decides.

Manuscript: *Same Event, Two Roots: Canonicalization Drift as an Integrity Threat in
Tamper-Evident Commitment Pipelines* (SCI-2027 / Springer LNNS).

## 1. Phạm vi & RQs
TO FREEZE @P00/P01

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
30 seeds dẫn xuất: TO FREEZE @P00/P01 (root seed 42 là giá trị duy nhất đã khóa).
Derivation rule: TO FREEZE @P00/P01

## 5. Metric dictionary
TO FREEZE @P00/P01

## 6. Baselines B0–B3 + quy tắc equal vector budget
Baselines B0, B1, B2, B3: TO FREEZE @P00/P01
Equal vector budget rule: TO FREEZE @P00/P01

## 7. Negative controls + omission look-alikes
TO FREEZE @P00/P01

## 8. Decision rules / go–no-go gates
TO FREEZE @P00/P01

## 9. Salt & receipt locking policy
TO FREEZE @P00/P01

## 10. Artifact & release plan
TO FREEZE @P00/P01
