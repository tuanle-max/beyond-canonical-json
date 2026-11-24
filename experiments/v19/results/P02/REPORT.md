# P02-R2 — Normative Contract Closure (REPORT, DRAFT)

Status: **DRAFT — corrective pass complete; contract NOT frozen; `pid_sem_v2` NOT published; P03/P04 unauthorized.**

## Corrective work completed
- Monetary arithmetic corrected (2.674999->267; normative KAT table); exact-decimal lexical policy (no float64).
- 30 float-valued legacy legs reconciled under D-09; legacy-reconstruction boundary documented.
- Timestamp `t` = integer epoch ms; sub-ms clamped to ms class; leap-second reject; int64 range.
- Currency-scale registry (USD/EUR/VND) fixes the 100-vs-100 distinction risk.
- Unicode reclassified as intentional NFKC->NFC (field-scoped; opaque preserved).
- FIELD_SEMANTICS.csv + admission precedence + ERROR_TAXONOMY.yaml.
- Decision register regenerated (uniform 16 cols, D-01..D-12, quoted) — schema valid.
- Complete semantic manifest candidate without self-digest; binding audit documented.
- Boundary suite rebuilt from complete base records (29 units: 13 D_K- / 2 D_K? / 14 D_K+) + parser raw-byte cases.
- Oracle independence & legacy-adjudication plans (Layer A/B) for P03.
- Commitment-v3 spec (design-level) resolves the P03 construction dependency; v2 unchanged.
- P01 closure: revision checksum manifest, raw-digest boundary disclosed, added incorrect-pair-relationship test.
- Manuscript SSOT: tex/v18.tex frozen at commit 40376da; git blob == 68d8c560; OI-01 CLOSED.

## Gate matrix
See `P02_GATE_MATRIX.csv` (G01–G20). Every gate cites an evidence path + actual result + limitation.

## Remaining before freeze
Experiment Lead review of the completed R2 contract; then optional `pid_sem_v2` publication. P03 requires
frozen construction + locked independent labels.