# TASK_REPORT — P00.4 (legacy vector validation & golden freeze)

| field | value |
|---|---|
| Task | **P00.4** |
| Date (UTC) | 2026-11-05T16:37Z |
| Branch | `exp/p00` @ `88b075c` (base) |
| Status | **BLOCKED at S1** — `docs/drtrea_mainnet_manifest.json` absent; escalated as **CR-0004** |
| Deliverables produced | **none** of the P00.4 artifacts (no `py/canon/hashing.py`, no `vectors/golden_v1.json`, no `derived/legacy_validation.csv`, `docs/FREEZE.md` untouched) |

## 1. S1 evidence

```text
Test-Path docs/drtrea_mainnet_manifest.json   -> False
docs/*.json                                   -> only synthetic_samples_k12.json,
                                                 synthetic_samples_e9.json   (P00.3 fixtures)
name sweep (manifest|mainnet|batch|cardano|drtrea) over Downloads / Desktop / Documents /
  OneDrive, depth 3                           -> only unrelated TREX manifests
                                                 (trex-experiments/REPRODUCIBILITY_MANIFEST.json …)
content sweep of 276 .json/.csv/.txt files under trex-experiments for
  r_prev | merkle_root | r_curr               -> 0 hits
content sweep of 6 .json files in Downloads for r_prev AND merkle_root
                                              -> 0 hits
```

So the manifest is missing from the machine, not merely from `docs/`. The Lead pre-announced this
exact behaviour at the P00.3 sign-off (“if the file is absent the agent will trigger S1 and stop”).

## 2. What was deliberately NOT produced, and why

| artifact | why not |
|---|---|
| `py/canon/hashing.py` | S1 stops the task; and the six formulas can only be *validated* against the 30 root-chains (BƯỚC 2). Writing them now would be untested code awaiting validation. |
| `derived/legacy_validation.csv` | requires the manifest |
| `vectors/golden_v1.json` (200 vectors) | **the decisive reason**: BƯỚC 4 makes the vectors irreversible (R6 freeze + read-only). Freezing before the formulas are checked against real mainnet roots would permanently lock in unverified formulas — precisely the failure mode this campaign studies. Correct order is validate (BƯỚC 2) → then freeze (BƯỚC 3–4). |
| `docs/FREEZE.md` (`golden_v1_sha`) | P00.4 §4.2 authorises this single edit, but there is no hash to record yet. Row is still `pending`. |

No placeholder formula, no dummy manifest, and no fabricated `r_curr` values were created.

## 3. Design question to settle before freezing (not itself a blocker)

The manifest carries **root-chain level data only** (`j`, `r_prev`, `merkle_root`, `r_curr`). It can
therefore validate exactly one of the six formulas — `root_chain` (40 of the 200 vectors). The other
160 vectors (`leaf_legacy` ×40, `internal_node` ×40, `leaf_v2` ×40, `s2_leaf_v1` ×20,
`s2_leaf_v2` ×20) would be produced by the generator *from the same implementation* and compared
against that same implementation: a **regression lock, not independent conformance evidence**.

Two ways to resolve, for the Lead to choose:

1. supply at least one independent worked example per formula (e.g. a published leaf / internal-node
   pre-image and hash from the pilot artifact repository); or
2. accept, and record explicitly in `TASK_REPORT_P00_4.md` and `docs/SCHEMA_TRACE.md`-style
   provenance that the 160 vectors are a regression lock.

## 4. Deviation list

**Empty.** `git status` shows only `docs/CHANGE_REQUEST.md` (this escalation) plus the Lead's own
pre-existing `tex/*` work. `schema/*`, `pins/*`, `vectors/*`, `scripts/smoke_*`,
`py/canon/tests/*`, `crates/boo/*`, `docs/{EXPERIMENT_PROTOCOL,business_rules,SCHEMA_TRACE}.md`,
`AGENTS.md`, `CODEOWNERS`, `Makefile` — untouched.

## 5. Reproduce this finding

```bash
ls docs/drtrea_mainnet_manifest.json                # No such file
ls docs/*.json                                      # only the two P00.3 synthetic fixtures
find ~ -maxdepth 4 -iname '*manifest*.json' 2>/dev/null | grep -v '/\.git/' | head
# then, for any candidate found:
grep -l 'r_prev' <file> | xargs grep -l 'merkle_root'   # expect no candidate
```

## 6. Unblock checklist

1. Place `docs/drtrea_mainnet_manifest.json` — array of 30 objects, each
   `{j: int, r_prev: 64-hex, merkle_root: 64-hex, r_curr: 64-hex, tx_id: str, block: int}`.
2. Decide §3 (independent fixtures per formula, or accept a regression-lock label).
3. On (1): I run BƯỚC 1 → 2 (30/30 must match; any mismatch = S2, formula untouched, pair reported)
   → 3 → 4 (seal, `docs/FREEZE.md` row, read-only, commit) → 5.

Awaiting CR-0004 decision.
