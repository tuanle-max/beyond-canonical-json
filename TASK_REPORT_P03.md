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

