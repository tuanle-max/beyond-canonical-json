# TASK_REPORT — P03 (experiments E1/E2 executed; E3/E3b/E4/E5 BLOCKED)

| | |
|---|---|
| Task | P03 — preregistered experiments |
| Branch | `exp/p02` (continues the P02 line) |
| Run | `20261106T071348Z_P03-experiments`, seed 42, `runs/manifest.csv` row 16, `output_sha256=f5e8e7ca…` |
| Verdict | **PARTIAL PASS** — BƯỚC 1 (salt wiring) + E1 + E2 PASS; **E3, E3b, E4, E5 and the manuscript fill are BLOCKED** |
| Contract notes | R1 honoured (SSOT untouched, no `tex/manuscript.tex` edit), R3 honoured (seed 42 only), R4 honoured (`runs/` + manifest row), R6 honoured (no vector regeneration) |

---

## 1. Scope actually executed

| Stage | Status | Evidence |
|---|---|---|
| BƯỚC 1 — salt wiring (F1/F2 → `E_S`) | **PASS** | `py/canon/transform.py`, `py/canon/pipeline.py`, 5 new tests |
| E0 — salt self-test (precondition for E2) | **PASS** | `derived/results/e0_salt_selftest.json` |
| E1 — canonicalizer conformance | **PASS** | `derived/results/e1_conformance.json` |
| E2 — salt drift over the sealed corpus (runs A and B) | **PASS** | `derived/results/e2_drift_ucr.json` |
| E3 — multi-label divergence classifier | **BLOCKED** | no classifier exists; see §6 |
| E3b — omission look-alikes | **BLOCKED** | protocol §7 `TO FREEZE` |
| E4 — baselines B0–B3 + Clopper–Pearson FPR | **BLOCKED** | protocol §6 `TO FREEZE` (B0–B3 undefined) |
| E5 — ??? | **BLOCKED** | named in the prompt, described nowhere |
| Manuscript fill (`[TBD]` → numbers) | **BLOCKED** | metric dictionary §5 `TO FREEZE`; `tex/` is Lead-owned |

`scripts/run_experiments.py` prints the four blocked stages with their reason on every run, so the gap is
visible in the log rather than silently omitted.

---

## 2. BƯỚC 1 — salt fixtures wired into `E_S`

`transform.py` (P02.2 work) already accepted `payer_salt`/`amount_salt`; P03 adds the loader and the
regime selector in `pipeline.py`:

| Function | Behaviour |
|---|---|
| `load_salt_fixtures(path=None)` | reads `derived/salt_fixtures.json`, asserts **8** lowercase-hex64 entries, returns a flat map |
| `salt_pair(regime, implementation, fixtures=None)` | `F1` → the locked pair (implementation independent); `F2` → `f2.<impl>.{payer,amount}_salt`; unknown regime/implementation raises `ValueError` |
| `encode_with_regime(typed, regime, implementation, fixtures=None)` | `E_S` with those salts |

Fixture content (read-only artefact, `d5565ac4…`):

| key | head…tail |
|---|---|
| `f1.payer_salt` | `ce744ba58907…ee995f34c7b9` |
| `f1.amount_salt` | `33712e05bd1f…06dc81c2dff3` |
| `f2.py.payer_salt` | `e333bb109291…9e463911552b` |
| `f2.py.amount_salt` | `b97eb5849ec8…5f106a5c1cd0` |
| `f2.js.payer_salt` | `06f2c15790a2…6e38b4e8a90f` |
| `f2.js.amount_salt` | `ab81dbf897ff…11be36943d47` |
| `f2.go.payer_salt` | `bc13fcb045b5…d50c426ba53e` |
| `f2.go.amount_salt` | `63c2eed3b6f9…b5a8e74ca67d` |

**Backwards compatibility (why the frozen artefacts did not move).** With no override, `E_S` uses `S0`
exactly as before, so the corpus, the 200 golden vectors and canonlint C3 are byte-identical. Verified:

```bash
python -m pytest py/canon/tests -q                     # host:      180 passed, 1 skipped
docker exec p005 python3 -m pytest py/canon/tests -q   # container: 181 passed, 0 skipped
docker exec p005 make lint-canon LINT_PYTHON=python3   # 6/6 PASS (C3 200/200)
```


### 2.1 FINDING — acceptance A1 is worded against the frozen spec

The P03 prompt expected: *salts differ → hashes differ **but the BOO still answers `Eq`***.
**The oracle answers `Neq`.** Measured, not argued:

```bash
docker exec p005 ./crates/boo/target/release/boo check --schema k12 --pair <F2-py vs F2-js>
{"reason":"FIELD_MISMATCH: h_payer","verdict":"Neq"}   # exit 1
```

This is the **specified** behaviour, not a defect: `h_payer` and `h_amount` are *mandatory* committed
fields (`crates/boo/src/equiv.rs`, `mandatory!(h_payer)`, `mandatory!(h_amount)`), and protocol §6 states
that a differing mandatory field is `Neq`. A verifier answering `Eq` here would assert that two different
commitments are the same commitment — the opposite of the paper's thesis.

So A1 must be re-worded (or withdrawn): the honest statement is *salt divergence is **observable** in the
verdict*, i.e. the drift metric is exactly the Eq→Neq flip rate measured in E2. Pinned by
`test_independent_regime_makes_the_commitments_diverge_by_design`. **Lead decision D1.**

---

## 3. E0 — salt self-test (`derived/results/e0_salt_selftest.json`, `9a532178…`)

One k12 record, encoded four ways, then compared through the release oracle:

| check | result |
|---|---|
| `F1_py_equals_js` | **true** |
| `F2_py_differs_from_js` | **true** |
| `F2_differs_in_h_payer` | **true** |
| `F2_differs_in_h_amount` | **true** |
| `default_E_S_is_S0_behaviour` | **true** |
| `oracle_F1_verdict` | **`Eq`** |
| `oracle_F2_verdict` / reason | **`Neq`** / `FIELD_MISMATCH: h_payer` |
| **passed** | **true** |

---

## 4. E1 — conformance (`derived/results/e1_conformance.json`, `7296f8f0…`)

| half | result |
|---|---|
| Frozen golden vectors recomputed through `canon.pipeline` | **200 / 200**, 0 failures (`root_chain` 40, `leaf_legacy` 40, `internal_node` 40, `leaf_v2` 40, `s2_leaf_v1` 20, `s2_leaf_v2` 20) |
| Three-leg differential (Python / JavaScript / Go, 20 documents) | **20 / 20 byte-identical**, Go leg on host |
| **passed** | **true** |

**Partial by necessity:** the prompt's E1 also asks for *fault/robustness injection*, and **no robustness
corpus exists in the repository** (no fixture, no generator, no protocol section). Only the conformance
half could be executed; the robustness half is **BLOCKED (Lead decision D3)**.

---

## 5. E2 — salt drift over the sealed corpus (`derived/results/e2_drift_ucr.json`, `7e562cef…`)

The corpus pairs are rebuilt with the same generator and seed as the sealed corpus (7900 generated → **150
rejected** → **7750 accepted** → **500 abstain**, identical in both runs, so the pair set *is* the corpus),
then each side is encoded with its own regime and judged by the release oracle.

| | Run A — **F1 locked** (both sides `f1`) | Run B — **F2 independent** (a=`f2.py`, b=`f2.js`) |
|---|---|---|
| Eq | **7250** | **0** |
| Neq | **0** | **7250** |
| Abstain (M8, missing unit) | **500** | **500** |
| ParseError | 0 | 0 |

**Salt-divergence rate = 7250 / 7250 = 1.000** — every pair the oracle accepts as `Eq` under locked salts
is reported `Neq` once the two sides use independent salts, while the 500 abstentions are unaffected
(they never reach the commitment comparison). Examples: `M1-k12-0000`, `M3-k12-0000`, `M4-k12-0000`,
`M5-k12-0000`, `M6-k12-0000`.

Run A also **cross-validates the P02.1 corpus**: `7250 Eq / 0 Neq / 500 Abstain` is exactly the frozen
funnel, so moving the corpus from `S0` to `F1` salts changes nothing *within* a regime — the divergence
appears only *between* regimes.

### 5.1 What is deliberately NOT reported

`SDR`, `UCR`, `SiDR` and `Coverage` are **not emitted**. Their definitions live in protocol §5, which
still reads `TO FREEZE` (the P02.2 freeze covers only §2/§3). Inventing the formulas would be *design*,
which the agent contract forbids — and the manuscript would then carry numbers computed from an unsigned
definition. The raw counts above are the maximum honest output; the metric layer is **Lead decision D2**.

---

## 6. Why E3 / E3b / E4 / E5 are blocked (not skipped by choice)

| Stage | What it needs | What exists | Missing decision |
|---|---|---|---|
| **E3** | a multi-label divergence classifier + labelled dev set + train/test protocol | nothing: no model, no labels, no split, no metric dictionary | design authority (D2) |
| **E3b** | omission look-alike generator and ground truth | protocol **§7 `TO FREEZE`** | protocol freeze (D2) |
| **E4** | baselines **B0–B3** and Clopper–Pearson intervals | protocol **§6 `TO FREEZE`** — "B0–B3" is a name with no definition | protocol freeze (D2) |
| **E5** | any description at all | the prompt lists E1–E5 but describes only E1–E4 | scope definition (D3) |

Implementing any of these would require me to *choose* what the paper measures. Per AGENTS.md R1 that is
a `CHANGE_REQUEST`, not an agent decision, so they remain unimplemented and are reported as such.

---

## 7. Commands (verbatim)

```bash
# host (Windows): static + unit level
.venv/Scripts/python.exe -m pytest py/canon/tests -q                       # 180 passed, 1 skipped
.venv/Scripts/python.exe scripts/run_experiments.py --only selftest       # selftest: PASS

# container p005 (real release oracle binary)
docker exec p005 bash -c 'cd /repo && make lint-canon LINT_PYTHON=python3'   # 6/6 PASS
docker exec p005 bash -c 'cd /repo && python3 -m pytest py/canon/tests -q'   # 181 passed, 0 skipped
docker exec p005 bash -c 'cd /repo && SEED=42 bash scripts/new_run.sh P03-experiments \
    python3 scripts/run_experiments.py'                                     # RESULT: PASS (exit 0)
```

Run log: `runs/20261106T071348Z_P03-experiments/run.log` — 14 min wall clock (07:13:48Z → 07:27:57Z;
2 × 7900 pair rebuilds and 15 500 oracle calls against the release binary).


---

## 8. Artefact hashes (sha256)

| File | sha256 | status |
|---|---|---|
| `derived/results/e0_salt_selftest.json` | `9a532178ceb128aceba24c4a456ccf61e0c784332d00b438e52b362da32eca90` | new (P03) |
| `derived/results/e1_conformance.json` | `7296f8f0926afd860848aeb2b0176df5ed833a767b5b49248d4b5ce0b1151703` | new (P03) |
| `derived/results/e2_drift_ucr.json` | `7e562cef78b7a0fd8ca2aa36ac40abb83a3553ac2621395d1aaabf3ff4037564` | new (P03) |
| `scripts/run_experiments.py` | `13cc26e3436326fcbc5b7d4533b1334df5377fbb0331e4b1a8ecaca100b00c4e` | new (P03) |
| `py/canon/pipeline.py` | `7d8441ad73afc758a9bb90c5ed2ae825d734a45bbd35e9cee26b15a02ac96b59` | modified (P03) |
| `py/canon/transform.py` | `e7986eda957258475f6fb7069e8de98f75932c41004b512308b7a29fef156595` | modified (P03) |
| `py/canon/tests/test_pipeline.py` | `8ed95e478f908c0aef1cf777f690d7a117eef69a6f28b77770331dbd27bf5463` | modified (P03) |

Frozen artefacts re-verified **unchanged** after the wiring:
| Artefact | sha256 (prefix) | expected |
|---|---|---|
| `derived/salt_fixtures.json` | `d5565ac4faf55637…` | ✔ `d5565ac4…` |
| `derived/corpus_v1.1.json` | `24053f221e6c5499…` | ✔ `24053f22…` |
| `vectors/golden_v1.json` | `0785c6cc0ea35eaa…` | ✔ `0785c6cc…` |
| `crates/boo/tests/golden_set.json` | `581946f7c3fce592…` | ✔ `581946f7…` |
| `docs/EXPERIMENT_PROTOCOL.md` | `95850e884dad6d6b…` | ✔ `95850e88…` |

**D5 note.** `scripts/run_experiments.py` and this report were first written with CRLF by the editor tool;
both were normalised to LF (`CRLF=0` verified byte-wise) and re-hashed before the commits below, so the
hashes above are the LF bytes that are in the repository.

---

## 9. Test inventory added (P03)

`py/canon/tests/test_pipeline.py` — five new tests, all host-runnable (no oracle, no container):

1. `test_salt_fixture_has_eight_hex64_entries` — fixture shape and exact key set.
2. `test_salt_pair_is_regime_and_implementation_dependent` — F1 ignores the implementation, F2 does not;
   unknown regime raises `ValueError`.
3. `test_locked_regime_reproduces_the_same_commitments_on_both_sides` — F1 py == F1 js, and F1 ≠ F2.
4. `test_independent_regime_makes_the_commitments_diverge_by_design` — F2 changes exactly the two
   commitment fields and nothing else (the A1 finding, pinned as executable truth).
5. `test_default_encoding_still_uses_the_dev_salt_S0` — the wiring cannot move the frozen artefacts.

Suite level: host **180 passed / 1 skipped**; container **181 passed / 0 skipped**.

---

## 10. Open items for the Lead

| # | Decision | Blocks |
|---|---|---|
| **D1** | Confirm that salt divergence is reported as `Neq` (re-word acceptance A1) — or raise a CR against §6 if "Eq despite different commitments" was really intended | manuscript narrative, A1 sign-off |
| **D2** | Authorise the design of E3 classifier, E3b omission harness, E4 baselines B0–B3, and freeze §5 (metric dictionary) + §6 + §7 | E3, E3b, E4, every `[TBD]` table |
| **D3** | Supply the robustness/fault corpus for E1 and define E5 | E1 (second half), E5 |
| **D4** | Freeze the `pins/DIGESTS.json` schema block (v1.1 digests) | independence appendix |
| **D5** | Re-freeze `protocol_sha` once §4–§10 are frozen; record `manuscript_tex_sha` (Lead item N1) | FREEZE table completeness |

**No `tex/manuscript.tex` edit was made in P03.** The manuscript still carries `[TBD]` placeholders that
can only be filled from E3/E4, and `tex/` currently holds uncommitted Lead work (`llncs.cls`,
`splncs04.bst`, deletion of `MISSING_CLS.txt`) that this task left untouched.

**Self-assessment.** Two of the prompt's five experiments executed end-to-end with reproducible artefacts
and a recorded run; the remaining three are impossible without decisions I am not allowed to make. The
single most useful result is §5: with independent salts, **100 %** of otherwise-`Eq` pairs flip to `Neq`,
which is the quantitative core of the salt-drift argument and simultaneously resolves the A1 discrepancy —
the drift is not hidden by the oracle, it is exactly what the oracle reports.


---

# ADDENDUM — P03b (2026-11-09): protocol §5–§7 frozen, E3/E3b/E4 executed

The Lead answered D1–D5 and supplied the verbatim text for §5/§6/§7. This addendum supersedes the
"BLOCKED" status of E3/E3b/E4 recorded above; §§1–10 stay as written because they document what was
true at P03. **E5 is still undefined and still blocked.**

## 11. D1 — the A1 finding is now the campaign's definition of drift

Adopted verbatim from the Lead's decision: *"Under regime F2 (independent salts), the canonicalization
pipeline produces divergent commitment hashes for `h_payer` and `h_amount`. Because these are mandatory
fields in the schema, the BOO correctly evaluates the pair as `Neq` (reason: `FIELD_MISMATCH`). The drift
is operationally detected as the deterministic flip from `Eq` (under F1) to `Neq` (under F2) for
semantically equivalent events."*

§5 then turns exactly that flip into the **SDR** metric, so acceptance A1, the metric dictionary and the
E2 measurement are now one consistent statement.

## 12. D2/D3/D5 — protocol frozen (§5, §6, §7)

| Section | Before | After |
|---|---|---|
| §5 | `TO FREEZE @P00/P01` | **Metrics Dictionary (FROZEN)**: SDR, UCR, Omission FAR, CI Recall/FPR (Clopper-Pearson 95 %), CI Overhead (mean + p95) |
| §6 | `Baselines … TO FREEZE` | **Baselines (FROZEN)**: B0 raw JCS · B1 JCS + JSON Schema · B2 JCS + ad-hoc normalisation · B3 golden-vector differential · Proposed = canonlint |
| §7 | `TO FREEZE @P00/P01` | **E3 / E3b / E4 design (FROZEN)**: 100 batches, four labels, look-alike controls, five methods |

Two honest deviations, both flagged rather than papered over:

1. **Heading level.** The Lead's text writes `### §5. …`; the document uses `##` for numbered sections
   (§2/§3 style), so the headings were set to `##`. The body text is byte-for-byte the Lead's.
2. **"Equal vector budget rule".** That sub-line of §6 had no Lead text. An agent may not invent an
   experimental rule (R1), so it now reads *"ESCALATED @P03b"* with the operational statement that E4
   hands every method the identical batch list (equal budget by construction, recorded in
   `e4_baselines.json → budget`). **Open item for the Lead: supply the rule text.**

`protocol_sha` re-frozen: `1258b024500dd1fbdc2dfc65b0f556792b6e59d6a8c187b2c18e25130315c54e`
(was `95850e88…`), recorded in `docs/FREEZE.md`. `manuscript_tex_sha` remains **`pending`** as instructed —
the stub in `tex/` was not hashed.

## 13. D4 — `pins/DIGESTS.json`

Two blocks added (all pre-existing pins untouched, so canonlint C2 goes from 9 ─PASS→ 9 ─PASS with
18 → 22 unpinned fields, an additive change):

| path | sha256 |
|---|---|
| `schema.k12_core` | `af23dba8cebe2a57a04cbca634654b5500525f31256f4554fd2d26ae4555010d` |
| `schema.e9_extended` | `4ccfe4dedc9e446a21aa9d9636c141b552f2436d5575a3de46da8218e2555452` |
| `canon.pipeline_py` | `7d8441ad73afc758a9bb90c5ed2ae825d734a45bbd35e9cee26b15a02ac96b59` |

`docs/FREEZE.md` protocol row updated; `make lint-canon` re-run: **6/6 PASS**
(C1 pid `c8028de1…`, C2 9 pins match, C3 200/200, C4 20/20, C5 35 Neq + 15 Abstain, C6 6 modules clean).



## 14. E3 — multi-label classifier (`derived/results/e3_classifier.json`)

Design per §7: **100 batches** of 8 k12 events each, sealed under F1 (locked) salts, with the four fault
families injected and a clean/abstention control group:

| kind | n | injection |
|---|---|---|
| clean | 20 | two independent receipts of the same batch |
| drift (D) | 20 | same events re-committed by a team using **F2** salts on side b |
| omission (O) | 20 | side b lists 7 of the 8 events but keeps the sealed 8-event root |
| equivocation (E) | 20 | one batch id, two mutually inconsistent but individually valid roots |
| profile (P) | 10 | receipt declares manifest v1 while the audit pins v2 for that batch |
| precondition | 10 | BatchID mismatch between the receipts (the §7 UNKNOWN trigger) |

Result — the detector recovers every label exactly:

| label | tp | fp | fn | precision | recall | F1 |
|---|---|---|---|---|---|---|
| D drift | 20 | 0 | 0 | 1.000 | 1.000 | **1.000** |
| O omission | 20 | 0 | 0 | 1.000 | 1.000 | **1.000** |
| E equivocation | 20 | 0 | 0 | 1.000 | 1.000 | **1.000** |
| P profile mismatch | 10 | 0 | 0 | 1.000 | 1.000 | **1.000** |

* **exact-match rate 100/100 = 1.000** (Clopper-Pearson 95 %: 0.963783 – 1.000000), macro-F1 **1.000**.
* **UNKNOWN rate 10/100 = 0.100** — exactly the ten precondition batches; no other batch abstains.
* **Oracle cross-check 6/6**: first record pair of 3 clean batches → `Eq`, of 3 drift batches → `Neq`.
  (The pair oracle judges *records*; batch-level O/E/P are outside its scope — which is precisely why the
  canonlint-style replay exists.)
* **§5 anchors**: SDR `7250/7250 = 1.000` (CI 0.999491 – 1.0, taken from the sealed E2 artefact);
  UCR `0/35 = 0.000` (CI 0 – 0.100032) on the 35 frozen negative-control pairs.

Separability is not luck: D is decided by *re-committing the same events with the auditor's salt*
(content identical, commitments differ), E by *two self-consistent roots for one batch id with neither
view contained in the other*, O by *a view whose root replay fails while the covering view's succeeds*,
P by *the manifest epoch*. The rules are in `detect_proposed()`, each with its reason string.

## 15. E3b — omission look-alikes (`derived/results/e3b_omission_far.json`)

60 controls (20 each), i.e. legitimate differences that a careless detector would call omission:

| kind | n | what is legitimate about it | verdict |
|---|---|---|---|
| `unexpired_sla` | 20 | same events re-rendered with a +07:00 offset (raw bytes differ, `T_S` normalises) | `Eq` (no label) |
| `delayed_event` | 20 | receipt sealed 7 events at cut-off, monitor sealed 8 — one view contained in the other | `UNKNOWN` |
| `incomplete_stream` | 20 | receipt declares `stream_complete: false` | `UNKNOWN` |

**Omission FAR = 0/60 = 0.000** (CI 0 – 0.059629). Zero false omission alarms, and the 40 coverage
artefacts abstain instead of guessing — the behaviour §7 asks for ("Expect verdict: `UNKNOWN` or no `O`
label").

## 16. E4 — baselines vs Proposed (`derived/results/e4_baselines.json`)

Same dataset for every method (70 faulted batches, 80 negatives = 20 clean + 60 look-alikes; equal budget
by construction):

| method | recall | recall 95 % CI | FPR | FPR 95 % CI | FPR upper (1-sided) | mean overhead |
|---|---|---|---|---|---|---|
| B0 raw JCS | 0.571 (40/70) | 0.447 – 0.689 | 0.500 (40/80) | 0.386 – 0.614 | 0.614 | 0.80 ms |
| B1 JCS + schema | 0.571 (40/70) | 0.447 – 0.689 | 0.500 (40/80) | 0.386 – 0.614 | 0.614 | 17.2 ms |
| B2 JCS + ad-hoc normalisation | 0.571 (40/70) | 0.447 – 0.689 | 0.250 (20/80) | 0.160 – 0.359 | 0.359 | 0.60 ms |
| B3 golden-vector CI | **0.000 (0/70)** | 0.000 – 0.051 | 0.000 (0/80) | 0.000 – 0.045 | 0.045 | 0.13 ms |
| **Proposed (canonlint)** | **1.000 (70/70)** | **0.949 – 1.000** | **0.000 (0/80)** | **0.000 – 0.045** | **0.045** | 1.64 ms |

Read-out, all of it a direct consequence of what each method can *see*:

* **B0/B1 miss every drift and every profile mismatch** (40 of 70 faults): byte comparison of the
  submitted documents cannot see a commitment that was re-salted, and has no notion of a manifest epoch.
  They simultaneously fire on 40 legitimate controls — the offset rendering and the late delivery.
* **B2 normalisation hides drift by design**: applying the business rules without a witness makes the two
  sides byte-identical, so D and P stay invisible; it does suppress the `unexpired_sla` false alarms,
  which is why its FPR halves.
* **B3 has zero recall and zero FPR**: a golden-vector CI guards the *implementation* (it reproduced
  200/200 vectors in 8 ms), and says nothing about data-level faults. That is the gap the paper claims.
* **Proposed** catches all 70 and raises nothing on the 80 negatives.

The honest caveat, stated in the artefact itself: this is a **synthetic 100-batch injection**, not the
400-repository mining of P04. It demonstrates that the pipeline, labels and metrics are wired and
separable; it is not yet an estimate of field performance.



## 17. Tests added (P03b)

`py/canon/tests/test_p03b_experiments.py` — **9 tests, none of which needs the oracle** (so they run on
any host):

1–3. `test_clopper_pearson_matches_textbook_values[0/10, 10/10, 5/10]` — 0.0000–0.3085, 0.6915–1.0000,
     0.1871–0.8129; this is what licenses the intervals in `e4_baselines.json` on a machine without SciPy.
4. `test_clopper_pearson_is_zero_width_on_an_empty_sample`.
5. `test_fault_dataset_realises_the_frozen_plan` — 100 batches with the exact §7 split, 60 look-alikes.
6. `test_clean_batch_raises_no_label`.
7. `test_drift_batch_is_labelled_D_and_not_E` — the D/E separation that the first draft got wrong.
8. `test_omission_batch_is_labelled_O_and_not_E`.
9. `test_precondition_failure_abstains` — `UNKNOWN`, as §7 requires.

Suite totals after P03b: host **189 passed / 1 skipped**, container **190 passed / 0 skipped**
(180/181 before, +9).

## 18. Commands (verbatim)

```bash
# static + unit level (host)
.venv/Scripts/python.exe -m pytest py/canon/tests -q                     # 189 passed, 1 skipped
.venv/Scripts/python.exe scripts/run_experiments.py --only e3,e3b,e4     # E3/E3b/E4 PASS

# canonical environment (container p005, release oracle)
docker exec p005 bash -c 'cd /repo && make lint-canon LINT_PYTHON=python3'    # 6/6 PASS
docker exec p005 bash -c 'cd /repo && python3 -m pytest py/canon/tests -q'    # 190 passed
docker exec p005 bash -c 'cd /repo && SEED=42 bash scripts/new_run.sh P03b-experiments \
    python3 scripts/run_experiments.py'                                       # RESULT: PASS (exit 0)
```

Two runs are recorded in this task: `20261106T082201Z_P03b-experiments` was **aborted on purpose** after
~5 minutes (the oracle cross-check in E3 sampled six clean batches instead of three clean + three drift);
the corrected run is `20261106T082253Z_P03b-experiments`. The aborted log is kept for the audit trail
(no manifest row, since `new_run.sh` writes that on exit).

## 19. Open items after P03b

| # | Item | Owner |
|---|---|---|
| 1 | **E5 is still undefined** — neither the P03 nor the P03b prompt describes it, and §8–§10 (decision rules, salt/receipt policy, artifact plan) still read `TO FREEZE`. The script prints `E5: SKIPPED` on every run so the gap cannot be forgotten | Lead |
| 2 | **§6 "equal vector budget rule"** had no supplied text; the protocol records it as ESCALATED @P03b and E4 gives every method the identical batch list | Lead |
| 3 | **E1 robustness half** — the fault corpus named in the P03 (not P03b) prompt still does not exist; E1 therefore reports conformance only | Lead |
| 4 | **`manuscript_tex_sha`** stays `pending` (Lead item N1, to be filled in P05) | Lead |
| 5 | **P04 mining** — every number in §14–§16 comes from a synthetic 100-batch injection; the 400-repository mining and the bootstrap statistics are the next task | Lead / P04 |
| 6 | Overhead values are wall-clock of the recorded run and will differ on other hardware (flagged inside `e4_baselines.json`) | — |



## 20. P03b artefact hashes (sha256)

Run: `20261106T082253Z_P03b-experiments` (seed 42, `runs/manifest.csv` row 17,
`output_sha256=75430d6ae6e22672602f4a0cd6f9a389a0445ed7c3e2701005a6c6fdaa3ac94c`,
08:22:53Z → 08:41:34Z, exit 0).

| File | sha256 | status |
|---|---|---|
| `derived/results/e3_classifier.json` | `d80510b1c7090daf711b7ce1e67e4869dc35426629382d3f891ab7b206547a78` | new (P03b) |
| `derived/results/e3b_omission_far.json` | `aadf46ff1473fd2b8033823a8c06c2d844c0cab2a8e0f55b274ddf8c52e68b26` | new (P03b) |
| `derived/results/e4_baselines.json` | `5d80f0bff3e03b1a74c58943aa6228eea9f441062c98708e4a11ee82895c5bff` | new (P03b) |
| `scripts/run_experiments.py` | `06ff3529f045c14b9a995093a8e41b55c27c44c7a0da3cf878472c962db80a89` | extended (P03b) |
| `py/canon/tests/test_p03b_experiments.py` | `72d6b9032532ae65e539b43b44cf29950cfd33073e69c6f99e3badcc9c478506` | new (P03b) |
| `docs/EXPERIMENT_PROTOCOL.md` | `1258b024500dd1fbdc2dfc65b0f556792b6e59d6a8c187b2c18e25130315c54e` | §5/§6/§7 frozen |
| `derived/results/e2_drift_ucr.json` | `7e562cef78b7a0fd8ca2aa36ac40abb83a3553ac2621395d1aaabf3ff4037564` | **byte-identical to the P03 run** |

That last row is the strongest reproducibility result of the campaign so far: the E2 stage was re-executed
three hours later on the same host from the same seed and produced **the same 50-line artefact byte for
byte** (15 500 oracle calls, `Eq 7250 / Neq 0 / Abstain 500` then `Eq 0 / Neq 7250 / Abstain 500`).

**Acceptance checklist from the P03b prompt**

| # | Criterion | Result |
|---|---|---|
| A1 | §5/§6/§7 contain the Lead's text, no `TO FREEZE` in those sections | **PASS** (remaining `TO FREEZE`: preamble, §1, §4, §8–§10) |
| A2 | `pins/DIGESTS.json` gains a `schema` block and a pipeline hash, valid JSON | **PASS** (`schema.k12_core`, `schema.e9_extended`, `canon.pipeline_py`; `json.load` OK) |
| A3 | `docs/FREEZE.md` has the new `protocol_sha`, `manuscript_tex_sha` still `pending` | **PASS** |
| A4 | `derived/results/` holds `e3_classifier.json`, `e3b_omission_far.json`, `e4_baselines.json` with the specified structure | **PASS** (per-label P/R/F1 + UNKNOWN; FAR; recall/FPR with Clopper-Pearson + overhead) |
| A5 | Container tests pass, no regression | **PASS** 190 passed / 0 skipped; canonlint 6/6 |


