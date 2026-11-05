# TASK_REPORT — P00.3 (source-to-schema trace & mutator applicability)

| field | value |
|---|---|
| Task | **P00.3** |
| Date (UTC) | 2026-11-05 |
| Branch | `exp/p00` @ `07f2003` (base) |
| Status | **BLOCKED at BƯỚC 1** — escalated as **CR-0003** (`docs/CHANGE_REQUEST.md`) |
| Deliverables produced | **none of the P00.3 artifacts** (no schema content, no validator, no trace table, no CSVs) — by design, see §2 |

## 1. Why this task stopped

P00.3 requires extracting a **7-field K-12 core** and a **13-field E9** schema from
`docs/DR-TEA_IEEE_Access_2026.pdf` §VII-A + Table 14, cross-checking it against claims 3 and 13 of
`docs/Patent_Application_2026.pdf`, mapping M1–M10 onto those fields, and validating 100 sample
records. Six independent blockers were found before any artifact could be written (AGENTS.md R1:
ambiguity → stop + CR + wait for the Lead; R2: never invent the numbers/fields).

| # | blocker | evidence (verbatim) |
|---|---|---|
| **B-1** | The three declared inputs are **not in the repo** (S1/S2 by the letter) | `Test-Path docs/DR-TEA_IEEE_Access_2026.pdf` → `False`; `…/Patent_Application_2026.pdf` → `False`; `…/DR-TEA_artifact_samples.json` → `False`; `git log --all --name-only` → no `pdf|samples|DR-TEA|Patent` hit; `git stash list` → empty; `docs/` holds only 6 `.md` files |
| **B-2** | §VII-A + Table 14 do **not contain a field schema** | §VII-A is `\subsection{Workloads}` → describes W1 (K-12 SSC, 100,000 events) and W2 (secondary domain, 50,000 events); Table 14 (`\label{tab:domain}`, "Domain transferability (E9)") has columns *Domain │ Events │ Schema │ T_verify,e2e │ Throughput* and only says “**+6 fields**” without naming them |
| **B-3** | The six domain field names appear **nowhere** in the paper | `Select-String` over the full paper source for `meter_id|utility_type|semester|faculty|university_id|bill_period` → **0 relevant hits** (matches were an author affiliation, one SLA bullet, one table header) |
| **B-4** | **S3 likely triggered**: source vocabulary ≠ the field names the task assumes | Claim 3 enumerates *global event identifier · source sequence number · beneficiary identifier · obligation data structure identifier · entity identity cryptographic commitment · transaction …*; the M1–M10 table assumes `timestamp · obligation_ref · amount · status`. Claim 13 is about Merkle-proof/omission-detection logic, **not** “sensitive data as field-level commitments” as the task describes |
| **B-5** | Step 4 is impossible: **no 100-record sample file exists** | recursive scan of `Downloads`, `Documents`, `OneDrive` and the repo → only npm `package.json`/`tsconfig` noise; no artifact-sample JSON. Generating 100 records myself would manufacture evidence (R2) |
| **B-6** | `jsonschema` is not an approved dependency (R7) | `.venv`: `pip show jsonschema` → `Package(s) not found`; `import jsonschema` → `ModuleNotFoundError`; `pins/requirements.in` = `rfc8785==0.1.3 / pytest / hypothesis`; `pins/*` is in the P00.3 forbidden list |

## 2. What was deliberately NOT produced

| artifact | why |
|---|---|
| `schema/k12_core.json`, `schema/e9_extended.json` | the 7 core fields and the 6 domain fields have no in-source definition; inventing them would fabricate the experiment's schema (R2) and silently redefine the paper's own data structure (R8) |
| `py/canon/schema_validator.py` | depends on B-6 (dependency decision) and on the schema files above |
| `docs/SCHEMA_TRACE.md` | the M1–M10 → field mapping cannot be sourced; the file still contains its mandated stub `TO FILL @P00.3` |
| `derived/schema_validation_{k12,e9}.csv` | depends on B-5 |

`schema/*.json` still hold their P00.1 stubs and `derived/` still contains only `.gitkeep` — **no
placeholder fields were added anywhere**.


## 3. Read-only reconnaissance (NOT the specified inputs, NOT used as an extraction source)

Found on the authoring host, outside the repository — recorded so the Lead can decide what to do
with them:

| path | size | relevant structure |
|---|---|---|
| `C:\Users\lemin\Downloads\01. IEEE Access - Omission-Aware DR-TEA.pdf` | — | the DR-TEA paper (PDF) |
| `C:\Users\lemin\Downloads\01. IEEE Access - Omission-Aware DR-TEA.tex` | 75,922 B | `\subsection{Workloads}` @L358; W1/W2 @L360–L365; `\label{tab:domain}` (E9) @L669 |
| `C:\Users\lemin\Downloads\03.USPTO_Patent_Application.md` | 20,860 B | 18 claims; claim 3 @L101, claim 13 @L121+ |

They were used **only** to test whether the task's premise holds (B-2/B-3/B-4). No content from
them was copied into the repo, and no schema was derived from them.

## 4. What unblocks P00.3 (Lead decision, CR-0003)

1. Put the three files into `docs/` under the exact spec names, **or** authorise the `Downloads`
   equivalents as the extraction source (decision **(c)** in CR-0003).
2. **Resolve the source mismatch**: §VII-A/Table 14 carry no field list, and the six domain field
   names are absent from the paper. Either point the agent to the section/appendix that *does*
   define them, or supply the canonical field list as a Lead-authored SSOT document.
3. Supply the 100 sample records (or explicitly authorise a **synthetic** fixture, labelled as such).
4. Decide B-6: pin `jsonschema` in `pins/requirements.in` (needs the `pins/*` freeze lifted for that
   one line) **or** authorise a dependency-free validator implementing only the draft-07 keywords
   the schemas use.

## 5. Deviation list

**Empty.** Nothing outside CR-0003 was changed: `git status` shows only `docs/CHANGE_REQUEST.md`
(this escalation) and `TASK_REPORT_P00_3.md`, plus the Lead's own pre-existing `tex/*` work.
`tex/`, `vectors/`, `pins/`, `scripts/smoke_*`, `py/canon/tests/*`, `crates/boo/*`,
`docs/EXPERIMENT_PROTOCOL.md`, `docs/business_rules.md`, `docs/FREEZE.md`, `AGENTS.md`,
`CODEOWNERS`, `Makefile` — all untouched.

## 6. Reproduce this finding (Lead's own check)

```bash
# B-1: the inputs are not there
ls docs/                                        # no *.pdf, no *samples*.json
git log --all --name-only | grep -Ei 'pdf|samples|DR-TEA|Patent' || echo "no history hits"
git stash list                                  # empty

# B-2/B-3: §VII-A is Workloads; the six domain names do not occur in the paper source
grep -n 'subsection{Workloads}\|label{tab:domain}' "<paper>.tex"
grep -nEi 'meter_id|utility_type|semester|faculty|university_id|bill_period' "<paper>.tex" || echo "0 hits"

# B-4: claim 3 / claim 13 wording
grep -n '^3\. \|^13\. ' "<patent>.md"

# B-5: no 100-record sample file anywhere
find . ~/Downloads -iname '*artifact*sample*' -o -iname '*samples*.json' 2>/dev/null | head

# B-6: dependency
.venv/Scripts/python -m pip show jsonschema   # not found
cat pins/requirements.in                     # rfc8785==0.1.3 / pytest / hypothesis
```

Awaiting the Lead's CR-0003 decision before any P00.3 artifact is written.
