# SCHEMA_TRACE — mutator applicability mapping (P00.3)

Scope: how each canonicalization mutator M1–M10 lands on a field that **actually exists** in the
authorised schemas `schema/k12_core.json` (10 properties) and `schema/e9_extended.json`
(16 properties).

Status: the field list was **supplied by the Experiment Lead** in the CR-0003 decision (B,
2026-11-05, `docs/CHANGE_REQUEST.md`). This document maps mutators onto that list and records, in
§2, exactly which parts of the provenance are corroborated by the source PDFs and which are
Lead-defined. No field was invented by the agent and no orphan mutator is left unmapped (§4).

## 1. Mutator applicability

Legend — ✓ = field present, ✗ = field absent, `h_amount` is the field-level commitment
`SHA-256(salt || minor_units)`.

| Mutator | Target field | Field in K-12? | Field in E9? | Source / provenance |
|---|---|---|---|---|
| M1 timezone | `timestamp` | ✓ | ✓ | Lead field list (CR-0003 B); `format: date-time`, ISO 8601 UTC |
| M2 Unicode | `faculty_code`, `utility_type` | ✗ | ✓ | E9 domain fields 2/6 and 6/6 (Lead field list); both are free-text-coded strings, so NFC/NFD variants are admissible targets |
| M3 null vs absent | `obligation_ref` | ✓ | ✓ | Lead field list; `required` in both schemas, so *absent* is a schema violation while `null` is a type violation — the two collapse differently but both are detectable |
| M4 numeric typing | `h_amount` (pre-image `minor_units`) | ✓ | ✓ | Lead field list; the canonical record carries only the commitment, so the mutator acts on the amount representation **before** commitment (see §3) |
| M5 decimal scale | `h_amount` (pre-image `minor_units`) | ✓ | ✓ | as M4 — `1234` vs `12.34` vs `1234.00` changes the pre-image and therefore the digest |
| M6 enum case | `status` | ✓ | ✓ | Lead field list; `enum: [COUNTERSIGNED, PROVISIONAL, DISPUTED]` — case variants (`countersigned`) are detectable drift |
| M7 date format | `timestamp` | ✓ | ✓ | Lead field list; `format: date-time` — offset vs `Z`, second precision, space separator |
| M8 unit scaling | `h_amount` (pre-image `minor_units`) | ✓ | ✓ | Lead field list; cents vs đồng vs thousands changes the pre-image. The “+ metadata” variant in the P00.3 draft has **no** canonical field — recorded as not applicable at field level (§3.2) |
| M9 whitespace | `utility_type` | ✗ | ✓ | E9 domain field 6/6 (Lead field list); leading/trailing/inner whitespace is schema-legal for a string but changes the bytes |
| M10 compound split | `bill_period` | ✗ | ✓ | E9 domain field 5/6 (Lead field list); `^[0-9]{4}-[0-9]{2}$` vs a split `{period_year, period_month}` representation |

Every mutator lands on a real field: **10/10 mapped, 0 orphans** (acceptance A5).

## 2. Provenance status — what is verified and what is not

Verified by the agent (commands in §5):

| claim | verdict |
|---|---|
| The DR-TEA paper has a `\subsection{Workloads}` (W1 = K-12 SSC workload, 100,000 events; W2 = secondary-domain, 50,000 events) | **verified** in the LaTeX source of the paper |
| Table 14 (`\label{tab:domain}`, “Domain transferability (E9)”) reports the secondary domain as **“+6 fields”** | **verified** — the *count* of six domain fields is corroborated |
| The six domain field **names** (`semester`, `faculty_code`, `university_id`, `meter_id`, `bill_period`, `utility_type`) | **NOT FOUND** in any downloaded version of the paper (0 hits across 110+ `.tex` files) and not enumerated in Table 14 |
| Patent claim 3 enumerates the K-12 core fields under exactly these names | **NOT CONFIRMED** — claim 3 uses a different vocabulary (*global event identifier · source sequence number · beneficiary identifier · obligation data structure identifier · entity identity cryptographic commitment · transaction …*) |
| Patent claim 13 covers “sensitive data as field-level commitments” | **NOT CONFIRMED** — the claim describes detecting an out-of-range/invalid Merkle proof against the final settlement commitment (omission-detection logic) |
| The sentence quoted for §VII-A p.145931 (“The schema differs from W1 by adding six domain-specific fields …”) | **NOT FOUND** in any available copy |

Consequence: the field names in §1 are recorded as **Lead-authorised (CR-0003 decision B)**, not as
quotations from the paper or the patent. The agent did not transcribe a page-level citation it could
not verify (AGENTS.md R2). If the Lead wants the paper/patent naming to be the SSOT, the schema
property names must be re-issued in a Lead-authored source document and this table regenerated.

## 3. Application-point notes (why M4/M5/M8 target a commitment)

1. The canonical evidence record stores **only** `h_amount = SHA-256(salt || minor_units)`; the
   plaintext amount is deliberately not a field of the record (that is the field-level-commitment
   design the experiment tests). M4 (numeric typing), M5 (decimal scale) and M8 (unit scaling)
   therefore act on the **pre-image** of `h_amount`: mutating the representation of the amount before
   commitment yields a different `h_amount` for the same economic value, which is precisely the drift
   the campaign measures. The mutator's *observation point* is the commitment field; its *injection
   point* is upstream of ingestion.
2. M8's “+ metadata” wording from the P00.3 draft has no counterpart in the authorised schema —
   there is no `metadata` property, and adding one is not permitted (R8: no field invention to make a
   mutator fit). It is recorded here as **not applicable at field level**; any metadata effect would
   live in the receipt envelope, which is outside the canonical record and out of P00.3 scope.
3. M2 targets two E9-only fields; M9 and M10 each target one E9-only field. All four are correctly
   marked absent from K-12, so the mutator set is *applicable* to E9 and *inapplicable* to K-12 for
   those rows — that asymmetry is the point of the transferability workload (W2), not a gap.

## 4. Orphan check (acceptance A5)

Automated check — every field named in §1 must exist in the corresponding schema's `properties`:

```bash
.venv/Scripts/python - <<'PY'
import json, pathlib
k12 = json.loads(pathlib.Path("schema/k12_core.json").read_text(encoding="utf-8"))
e9 = json.loads(pathlib.Path("schema/e9_extended.json").read_text(encoding="utf-8"))
mapping = {                      # mutator -> (K-12 target or None, E9 target)
    "M1":  ("timestamp",        "timestamp"),
    "M2":  (None,               "faculty_code,utility_type"),
    "M3":  ("obligation_ref",   "obligation_ref"),
    "M4":  ("h_amount",         "h_amount"),
    "M5":  ("h_amount",         "h_amount"),
    "M6":  ("status",           "status"),
    "M7":  ("timestamp",        "timestamp"),
    "M8":  ("h_amount",         "h_amount"),
    "M9":  (None,               "utility_type"),
    "M10": (None,               "bill_period"),
}
orphans = []
for mut, (k, e) in mapping.items():
    for schema, fields in (("k12", k), ("e9", e)):
        for name in (fields or "").split(","):
            if name and name not in (schema == "k12" and k12 or e9)["properties"]:
                orphans.append(f"{mut}->{schema}:{name}")
print("orphans:", orphans or "none", "| mapped:", len(mapping))
assert not orphans
PY
```

Result on this commit: `orphans: none | mapped: 10` → **A5 satisfied**.

## 5. Verify this document

```bash
# field counts (A1 / A2)
.venv/Scripts/python -c "import json,pathlib; \
  k=json.loads(pathlib.Path('schema/k12_core.json').read_text()); \
  e=json.loads(pathlib.Path('schema/e9_extended.json').read_text()); \
  print('k12 properties:', len(k['properties']), 'required:', len(k['required'])); \
  print('e9  properties:', len(e['properties']), 'required:', len(e['required']))"
#   expect: k12 properties: 10 required: 10 / e9 properties: 16 required: 16

# provenance checks behind §2
grep -n 'subsection{Workloads}\|label{tab:domain}' "<paper>.tex"
grep -nEi 'meter_id|utility_type|semester|faculty_code|university_id|bill_period' "<paper>.tex" || echo "0 hits"
grep -n '^3\. \|^13\. ' "<patent>.md"

# validation of the synthetic fixtures (A3)
.venv/Scripts/python -m canon.schema_validator --schema k12 --file docs/synthetic_samples_k12.json
.venv/Scripts/python -m canon.schema_validator --schema e9  --file docs/synthetic_samples_e9.json
```

