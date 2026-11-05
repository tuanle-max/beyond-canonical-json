# TASK_REPORT — P00.3 (source-to-schema trace & mutator applicability)

| field | value |
|---|---|
| Task | **P00.3** |
| Date (UTC) | 2026-11-05 |
| Branch | `exp/p00` (base `07f2003`) |
| Status | **PASS** — blocked at BƯỚC 1 as CR-0003, then executed under **Lead decision B** |
| Source note | *“Source files from Downloads directory (non-canonical names accepted per Lead decision B).”* |

History: the task first stopped because the three declared inputs were absent from `docs/` and the
paper's §VII-A/Table 14 carry no field list (CR-0003). The Lead then approved **Option B**: use the
Downloads copies as sources, adopt the Lead-supplied field list as SSOT, allow a **synthetic**
fixture, and approve pinning `jsonschema`. This report documents the execution of that decision.

## 1. Deliverables

| artifact | sha256 |
|---|---|
| `schema/k12_core.json` (10 properties) | `3113675be82ba844f584799289e2a458e9cca5ac02ffcb11b7031e499331dc06` |
| `schema/e9_extended.json` (16 properties) | `938c99d43bed43df164274cf6a7c693e89f0c22512b05455bf93856462562b9f` |
| `docs/SCHEMA_TRACE.md` | `98ce4ba7d408ebda37615fcaf4a00a9ec57198365d7829f6eed0a64907d9eb0c` |
| `py/canon/schema_validator.py` | `810b05abc4298a22595622d5a06f68133440500e040fa2867783649e373d717b` |
| `scripts/gen_synthetic_samples.py` | `83d641112c3c22d59f8d4b40277ad422f267b64a4aa7d6d26bd03d2d3f2533a0` |
| `docs/synthetic_samples_k12.json` (80 records) | `f1fcbfe338d1e0b31e1d257e7d712dc9b70e8373c8b97307cebcc2f9194e70ff` |
| `docs/synthetic_samples_e9.json` (20 records) | `9d606d6815ad27112a2e643ba06f7c2f5e441894d1c0e05d6c71970ee8d3c3ab` |
| `derived/schema_validation_k12.csv` (80 rows) | `ad6d207d617693fae4a0186e9bbc784146c5c8fc08cb163ba1327549f4e715e8` |
| `derived/schema_validation_e9.csv` (20 rows) | `ad218ab01338cbe6daac3902d1b36643466a2bb00b6dc14e6e6ba579b1ed7a68` |
| `pins/requirements.in` (+`jsonschema>=4.20.0`) | `42abd132c98074666df2789aac6de354a1bfb3051b840e3c9ca5755f6f363b9f` |
| `pins/DIGESTS.json` (python block + `packages`) | `b7d6124fc1dd26ad8ef04dbaa3d475f0c1f987e0efad5b358aaeb9452a71e7f4` |

## 2. Schema shape

* **K-12 core — 10 properties, all required** (`type` + `description` + `examples` on every one):
  `idem_key`, `source_seq`, `beneficiary_code`, `obligation_ref`, `h_payer`, `h_amount`, `channel`,
  `timestamp`, `status`, `ingestion_auth_tag`. Seven non-commitment evidence fields, the two
  field-level commitments `h_payer = SHA-256(salt || payer_id)` and
  `h_amount = SHA-256(salt || minor_units)` (both `^[a-f0-9]{64}$`), and the ingestion
  authentication tag.
* **E9 extended — 16 properties, all required**: the ten above plus `semester`, `faculty_code`,
  `university_id`, `meter_id`, `bill_period`, `utility_type`.

Two deliberate, disclosed choices (both recorded in CR-0003 note (d)):

1. the tenth field is named **`ingestion_auth_tag`** (acceptance A1 and BƯỚC 2.1 wording), whereas the
   Lead's inline JSON spelled it `ingestion_auth`;
2. `e9_extended.json` **inlines** the 16 properties instead of composing with
   `allOf: [{"$ref": "k12_core.json"}]` — semantically identical, but it makes the file count 16
   properties (A2) and lets it validate standalone/offline.

## 3. Mutator applicability (Bước 3.1 / acceptance A4)

Full table with per-row provenance in `docs/SCHEMA_TRACE.md` §1. Summary:

| Mutator | Target field | K-12? | E9? |
|---|---|---|---|
| M1 timezone | `timestamp` | ✓ | ✓ |
| M2 Unicode | `faculty_code`, `utility_type` | ✗ | ✓ |
| M3 null vs absent | `obligation_ref` | ✓ | ✓ |
| M4 numeric typing | `h_amount` (pre-image `minor_units`) | ✓ | ✓ |
| M5 decimal scale | `h_amount` (pre-image `minor_units`) | ✓ | ✓ |
| M6 enum case | `status` | ✓ | ✓ |
| M7 date format | `timestamp` | ✓ | ✓ |
| M8 unit scaling | `h_amount` (pre-image `minor_units`) | ✓ | ✓ |
| M9 whitespace | `utility_type` | ✗ | ✓ |
| M10 compound split | `bill_period` | ✗ | ✓ |

**A5: 0 orphans, 10/10 mapped** — machine-checked (`docs/SCHEMA_TRACE.md` §4, reproduced in §7).

## 4. Validation results (Bước 4.4)

Input: the **synthetic** fixtures (Lead-approved, seed 42, labelled in-file with `_note`,
`_generator`, `_seed`, `_schema`, `_count`).

| run | command | result |
|---|---|---|
| K-12 | `--schema k12 --file docs/synthetic_samples_k12.json` | **80/80 valid**, exit 0 |
| E9 | `--schema e9 --file docs/synthetic_samples_e9.json` | **20/20 valid**, exit 0 |
| **total** | 100 synthetic records | **100/100 pass their intended schema, 0 fail** (S5 not triggered: 0 % failure) |

Consistency cross-checks (informative, not part of acceptance):

| check | result | interpretation |
|---|---|---|

## 5. Deviations

**None.** No mutator was left orphaned, no field was invented, and no source was quoted that the
agent could not verify. The only departures from the *original* P00.3 text are the ones the Lead
itself ordered in decision B (Downloads as source, Lead-supplied field list, synthetic fixtures,
`jsonschema` pin, A3 re-pointed at the synthetic files) — recorded as decisions, not deviations.

## 6. Provenance caveat (must-read for the manuscript pin wording)

The agent could **not** verify the two citations that decision B supplied, and therefore did not
transcribe them as quotations (AGENTS.md R2):

| supplied claim | what the sources actually show |
|---|---|
| §VII-A p.145931 “explicitly states: *The schema differs from W1 by adding six domain-specific fields (semester, faculty_code, …)*” | The paper's §VII-A is `\subsection{Workloads}` (W1 = K-12 SSC 100,000 events; W2 = secondary domain 50,000 events). Table 14 (`tab:domain`) reports the secondary domain as “**+6 fields**” but **never names them**. The quoted sentence appears in **none** of the 110+ paper versions on disk, and the six names have **0 hits** in that corpus. |
| claim 3 enumerates the 10 K-12 fields under these names | Claim 3 uses a different vocabulary: *global event identifier, source sequence number, beneficiary identifier, obligation data structure identifier, entity identity cryptographic commitment, transaction …* |
| claim 13 covers “sensitive data as field-level commitments” | Claim 13 describes detecting a state event whose Merkle proof does not reach the final settlement commitment (omission-detection logic). |

Consequence: the schema property names are recorded as **Lead-authorised (CR-0003 B)**, and the
corroborated part is only the *count* (six domain fields, Table 14). If the manuscript is to cite the
paper/patent for these names, the Lead must re-issue the field list in a Lead-authored source (or
supply the exact section) — the schema can then be regenerated without touching any logic.

## 7. Acceptance

| ID | result |
|---|---|
| **A1** 10 properties, each with type + description + examples | **PASS** — `k12 properties: 10 required: 10`; key check OK |
| **A2** 16 properties | **PASS** — `e9 properties: 16 required: 16` |
| **A3** validator CLI runs, prints `N/N valid`, exit 0 | **PASS** — `python -m canon.schema_validator --schema k12 --file docs/synthetic_samples_k12.json` → `80/80 valid`, exit 0 (A3 re-pointed at the synthetic files by decision B; the e9 fixture gives `20/20 valid`) |
| **A4** trace table, 10 rows, source reference per row | **PASS** — `docs/SCHEMA_TRACE.md` §1 |
| **A5** no orphan mutator | **PASS** — `orphans: none, mapped: 10` |
| **A6** CSV row counts equal the input record counts | **PASS** — 80 and 20 data rows (+1 header each) |
| **A7** no forbidden file changed | **PASS with the decision-B additions** — see §8 |

## 8. Files touched (A7 accounting)

Original A7 allowed: `schema/*`, `py/canon/schema_validator.py`, `docs/SCHEMA_TRACE.md`,
`derived/schema_validation_*.csv`. Decision B added, so this task also touches:

| file | authority |
|---|---|
| `docs/synthetic_samples_k12.json`, `docs/synthetic_samples_e9.json` | decision B §3 |
| `scripts/gen_synthetic_samples.py` (generator, reproducibility) | decision B §3 (“sinh bằng Python script”) |
| `pins/requirements.in`, `pins/DIGESTS.json`, `pins/artifacts/jsonschema-4.26.0-py3-none-any.whl` | decision B §4 (explicit approval; `pins/*` was otherwise frozen) |
| `docs/CHANGE_REQUEST.md` (CR-0003 resolution) | task rule (S1–S5 escalation channel) |
| `TASK_REPORT.md`, `TASK_REPORT_P00_2.md` — one additive note each (no signed value altered) | keeps their RECOMPUTE blocks honest after P00.3 changed hashed files; see §11 |
| `TASK_REPORT_P00_3.md` | task OUTPUT list |

Confirmed untouched: `tex/*`, `vectors/*`, `scripts/smoke_*`, `py/canon/tests/*`, `crates/boo/*`,
`docs/EXPERIMENT_PROTOCOL.md`, `docs/business_rules.md`, `docs/FREEZE.md`, `AGENTS.md`,
`CODEOWNERS`, `Makefile`.

| E9 records against the **K-12** schema | 20/20 valid | E9 is a strict superset of the core fields — expected |
| K-12 records against the **E9** schema | 0/80 valid (exit 1) | the six domain fields are genuinely required by E9 — negative control proves the validator is not vacuous |

Per-record evidence: `derived/schema_validation_k12.csv` (80 data rows) and
`derived/schema_validation_e9.csv` (20 data rows), columns `record_id,valid,error_message`.

## 9. Environment notes

1. `jsonschema 4.26.0` installed into `.venv` from the pinned requirement; the wheel is archived in
   `pins/artifacts/` with sha256 `d489f15263b8d200f8387e64b4c3a75f06629559fb73deb8fdfb525f2dab50ce`.
   `pins/DIGESTS.json → python.packages` now lists both `rfc8785` and `jsonschema`; the flat
   `package/version/wheel/sha256` fields were kept so the P00.2 B1 verifier still passes unchanged
   (re-verified: `B1 OK: 5 blocks, every sha256 recomputes identical`).
2. `python -m canon.schema_validator` needs `py/` on `sys.path`. Registered once in the venv via
   `.venv/Lib/site-packages/canon_drift_py.pth` → `<repo>\py` (environment step, no new dependency).
   Equivalent alternatives verified: `PYTHONPATH=py python -m canon.schema_validator …` and
   `python py/canon/schema_validator.py …`.
3. `format: date-time` is enforced through `jsonschema`'s `FormatChecker` (off by default), so
   `timestamp` is really validated as RFC 3339.
4. Fixture generation is deterministic: re-running `scripts/gen_synthetic_samples.py` reproduces
   `f1fcbfe3…` and `9d606d68…` byte-for-byte (checked).

## 10. RECOMPUTE (Lead's self-check)

```bash
# 1. digests of every deliverable
sha256sum schema/k12_core.json schema/e9_extended.json docs/SCHEMA_TRACE.md \
          py/canon/schema_validator.py scripts/gen_synthetic_samples.py \
          docs/synthetic_samples_k12.json docs/synthetic_samples_e9.json \
          derived/schema_validation_k12.csv derived/schema_validation_e9.csv \
          pins/requirements.in pins/DIGESTS.json
# compare with §1

# 2. A1 / A2 (property counts)
.venv/Scripts/python -c "import json,pathlib; \
 k=json.loads(pathlib.Path('schema/k12_core.json').read_text()); \
 e=json.loads(pathlib.Path('schema/e9_extended.json').read_text()); \
 print(len(k['properties']), len(e['properties']))"          # expect: 10 16

# 3. A3 + A6
.venv/Scripts/python -m canon.schema_validator --schema k12 --file docs/synthetic_samples_k12.json
.venv/Scripts/python -m canon.schema_validator --schema e9  --file docs/synthetic_samples_e9.json
wc -l derived/schema_validation_k12.csv derived/schema_validation_e9.csv   # expect 81 and 21

# 4. fixtures reproducible from the seed (no drift)
.venv/Scripts/python scripts/gen_synthetic_samples.py
git diff --stat -- docs/synthetic_samples_k12.json docs/synthetic_samples_e9.json   # expect empty

# 5. regression: P00.2 gates still green
make test                                    # 13 passed (json.dumps guard over py/canon)
.venv/Scripts/python -m pip check
.venv/Scripts/python -m canon.schema_validator --schema e9 --file docs/synthetic_samples_k12.json --quiet
#   expect 0/80 valid and exit 1 -> the E9 requirement is real, not vacuous
```


## 11. Hash supersession (earlier reports are point-in-time)

P00.3 legitimately changed files whose sha256 are quoted in the two earlier reports. Those reports
were **not** rewritten — they record the state at their own sign-off — so the values below supersede
them. (This is also why a re-run of the P00.1/P00.2 `RECOMPUTE` blocks now differs for these paths.)

| file | quoted in | current sha256 |
|---|---|---|
| `docs/CHANGE_REQUEST.md` | `TASK_REPORT.md` §6 | `2fb791a9f97c3fb3d079d152e4ef0e38c3bb11e7f28369e44465a5ab8b1868bd` |
| `docs/SCHEMA_TRACE.md` | `TASK_REPORT.md` §6 | `98ce4ba7d408ebda37615fcaf4a00a9ec57198365d7829f6eed0a64907d9eb0c` (§1) |
| `pins/requirements.in` | `TASK_REPORT.md` §6 | `42abd132c98074666df2789aac6de354a1bfb3051b840e3c9ca5755f6f363b9f` (§1) |
| `pins/DIGESTS.json` | `TASK_REPORT.md` §6, `TASK_REPORT_P00_2.md` §10 | `b7d6124fc1dd26ad8ef04dbaa3d475f0c1f987e0efad5b358aaeb9452a71e7f4` (§1) |
| `schema/k12_core.json` | `TASK_REPORT.md` §6 | `3113675be82ba844f584799289e2a458e9cca5ac02ffcb11b7031e499331dc06` (§1) |
| `schema/e9_extended.json` | `TASK_REPORT.md` §6 | `938c99d43bed43df164274cf6a7c693e89f0c22512b05455bf93856462562b9f` (§1) |

Directory seals (`bash scripts/seal.sh <dir>`) **as of commit `18aa56a`** (point-in-time: any later change under `docs/` or `scripts/` shifts them, e.g. CR-0004; the live command is authoritative):

| dir | P00.1 report | current |
|---|---|---|
| `vectors/` | `b48aff93…` | `b48aff936ebd6da1753293041d458bb161551a3472ff62a4578cc05fd02e48bf` (unchanged) |
| `docs/` | `9300811e…` | `3fb1acaa335ef4a8e373debb84c5a45bcb47916fbd77e4f734a510c67c0c28c6` (+3 files: synthetic fixtures; modified: `SCHEMA_TRACE.md`, `CHANGE_REQUEST.md`, `SIGNOFFS.md`) |
| `scripts/` | `d28bc160…` | `625096a9fabda0db8c76d4a6ef9fcf8b3d2f0cd2d23f110b1b3fd89700be0fea` (+`gen_synthetic_samples.py`) |

`vectors/` is untouched (P00.3 does not touch vectors), so its seal still matches the P00.1 value —
useful confirmation that no frozen vector was disturbed.

