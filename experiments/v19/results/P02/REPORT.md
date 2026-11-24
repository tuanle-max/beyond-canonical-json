# P02-R1 — Normative Contract Preparation (REPORT, DRAFT)

Status: **DRAFT — Author Lead review required; NOT frozen.**

## Scope
Prepared the K-v2 draft contract, decision register, compatibility audit, and a 40-unit malformed-input
boundary suite to close the P01 M4 coverage gap. Nothing was executed against P03/P04; no K-v2 label is
frozen; no `pid_sem_v2` computed as authoritative.

## Deliverables (draft)
- `NORMATIVE_CONTRACT.DRAFT.md` — timestamp / monetary / unicode / null / alias / parser rules (F1–F5).
- `semantic_manifest_v2.DRAFT.json` — `contract_version: 2.0-DRAFT`, `pid_sem_v2: DRAFT-NOT-COMPUTED`.
- `CONTRACT_DECISION_REGISTER.csv` — 8 decisions (D-01..D-08), grouped PRESERVE / CLARIFY / INTENTIONAL / UNRESOLVED.
- `CONTRACT_APPROVAL_SHEET.md` — 4 substantive decisions requiring Author Lead.
- `ERROR_TAXONOMY.DRAFT.yaml`, `CONTRACT_COMPATIBILITY_MATRIX.DRAFT.csv`, `K_V1_TO_K_V2_IMPACT_REPORT.md`.
- `P02_BOUNDARY_VECTORS.DRAFT.jsonl` (40 units), `P02_BOUNDARY_ORACLE_RATIONALES.DRAFT.jsonl`,
  `MALFORMED_INPUT_COVERAGE_MATRIX.csv`.

## Substantive decisions awaiting Author Lead
1. D-03 negative amounts (prohibit vs accept).
2. D-04 monetary equivalence (exact vs quantized payable).
3. D-07 alias conflict (reject vs canonical-first).
4. D-02 leap second (reject vs accept).

## Compatibility
J01 330 units are expected unchanged under the recommended (PRESERVE/CLARIFY) decisions; negative-amount
and equivalence changes affect only NEW boundary cases. No historical label was changed.

## Gate
P02-R1 ready for Author Lead review. Contract is NOT approved; `pid_sem_v2` is NOT published; P03/P04
are NOT authorized.