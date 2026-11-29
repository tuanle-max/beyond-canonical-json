# P02-R3 — Final Normative Closure (REPORT, DRAFT)

Status: **DRAFT — closure complete; contract NOT frozen; pid_sem_v2 CANDIDATE only; P03/P04 unauthorized.**

## Executed verification (real computation)
- R3-01 binding: `NORMATIVE_ARTIFACT_BINDINGS.json` (real sha256, UTF-8/LF) + `semantic_manifest_v2.R3.CANDIDATE.json` (no self-digest). V01–V08 all PASS (`MANIFEST_BINDING_VERIFICATION.json`); candidate `pid_sem_v2 = fe5bb956…` (not published).
- R3-07 commitment-v3: `COMMITMENT_V3_KAT.jsonl` — empty/single/2/3/5/dup/reorder/changed-pid/changed-construction; two independent root paths agree; construction_digest `424f2620…`; changed pid/construction ⇒ distinct roots.
- R3-06 Layer B oracle: `J01_K_V2_ADJUDICATION.jsonl` — 330 units adjudicated by an independent K-v2 transform (no jcommon): 150/150 equal, 150/150 distinct, 30/30 abstain (`J01_K_V2_COMPATIBILITY.csv`).
- R3-05 Layer A boundary KAT: `P02_BOUNDARY_KAT.R3.jsonl` (25 units with full expected outputs) + `P02_BOUNDARY_PAIR_REGISTER.csv` (12 pairs).

## Gates
`P02_GATE_MATRIX.R3.csv` — R3-G01..G17 addressed (R3-G07 PASS_DRAFT: 25 units, 40 not mandatory).

## Caveats (honest)
- Boundary KAT: 25 units (below the 40 target; directive says 40 is not mandatory).
- Oracle is AI-adjudicated under the same research team (correlated-specification risk); no external human adjudication.
- Commitment-v3 validated at spec/KAT level only; no implementation exists yet.

## Standing
Awaiting Experiment Lead review to freeze K-v2 and authorize P03. P03/P04 NOT started.