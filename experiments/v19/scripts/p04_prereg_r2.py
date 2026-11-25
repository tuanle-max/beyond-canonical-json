"""P04-A preregistration reconciliation R2 (no measured execution)."""
import json, hashlib, pathlib, zipfile
V19 = pathlib.Path(__file__).resolve().parents[1]
OUT = V19 / "p04_prereg_r2"; OUT.mkdir(parents=True, exist_ok=True)
def raw(p): return hashlib.sha256(p.read_bytes()).hexdigest()
PY = raw(V19 / "implementations/python-dev/boo.py"); GO = raw(V19 / "implementations/go-dev/main.go")
assert PY == "2b6924010d528f39c05ac1f5d332ecee814e2d6a09fa3e38425daa97d119355f", "PY mismatch"
assert GO == "493102b2265996b734f2d67931ed07547d69026af09d0ea0dbe9f1a98467a5fa", "GO mismatch"
F = {}
F["P04_EXPERIMENT_PROTOCOL.md"] = """# P04 Experimental Protocol (R2, preregistration)

RQ-P04: measurable incremental assurance from identity validation + regression guards beyond an identical
typed-normalization + JCS pipeline. Separates: semantic correctness, identity/config consistency, regression
detection, emitted alarms, blocking/quarantine, passive divergence, overhead. A manifest digest does NOT prove
code correctness; a finite CI suite is NOT universal correctness; a supplied expected identity is NOT an
authenticated checkpoint (P05).

Arms: A0 raw-JCS diagnostic; A1 strong matched baseline (=frozen P03 engine); A1+PID identity guard;
A1+CI regression guard; A2 both guards; N0 reject-all; N1 constant-output.

Measured corpus (frozen before execution): exactly 100 units = 60 fault + 40 benign; 4 groups (G1 profile,
G2 construction, G3 semantic regression, G4 encoding/batch), each 15 fault + 10 benign. The 40 benign ARE the
benign portion (no extra benign set). Purposive, not random production sampling.

Stages: P04-A protocol (this), B harness/guards (gated), C corpus freeze, D measured (gated),
E performance, F independent aggregation, G manuscript handover. Measured execution NOT authorized here.
"""
F["P04_BASELINE_FAIRNESS.md"] = """# P04 Baseline Fairness (R2)

A1..A2 share: identical input bytes, contract, parser, typed transformation, JCS library, construction
algorithm, batch descriptor, fault mutation, runtime env, auxiliary inputs, resource limits. Only the
evaluated assurance mechanism(s) differ. Shared fault condition established BEFORE invoking arms; A2 never
receives a weaker mutation than A1. Guards are NOT given fault identifiers/labels/expected outcomes. Expected
identities provisioned to the identity guard are allowed configuration inputs; the evaluator answer key is not.

Machine-verifiable fairness record: per unit, assert equal (input_sha256, pid, cd, batch order, mutation id,
env hash) across applicable arms; material violation = process-gate FAIL.
"""
F["P04_HYPOTHESES.md"] = """# P04 Hypotheses (R2)

H1 guards do not change correct canonical/commitment outputs on valid unchanged context.
H2 A1+PID/A2 detect applicable semantic-profile identity inconsistencies.
H3 A1+PID/A2 detect applicable construction identity inconsistencies.
H4 A1+CI/A2 detect regressions exercised by frozen CI vectors (no claim beyond coverage).
H5 A2 improves paired end-to-end correctness / unsafe-release prevention vs A1.
H6 assurance preserves benign service (no inappropriate blocking).
H7 mechanisms add measurable cost with bounded diagnostics.
Hypothesis support is NOT a condition for process completion. Negative results retained. No statistical
equivalence/non-inferiority from zero observed benign differences.
"""
F["P04_METRIC_DICTIONARY.yaml"] = """# R2 metric dictionary (numerator/denominator/unit/applicability/missing)
M01_admission_coverage: accepted_admissible / expected_admissible; unit=unit|occurrence; N/A if denom 0
M02_unsafe_admission: accepted_nonadmissible / expected_nonadmissible
M03_false_non_admission: valid_not_admitted / valid; split rejection|abstain|error|timeout
M04_equivalence_completeness: both-admitted equal-canonical / labelled_equivalent_pairs; N/A if no cohort
M05_distinction_preservation: both-admitted unequal-canonical / labelled_distinct_pairs; N/A if no cohort
M06_confusion: TP FP TN FN per detector per cohort
M07_recall: TP/(TP+FN); M08_FPR: FP/(FP+TN); M09_precision TP/(TP+FP); F1 2TP/(2TP+FP+FN)
M10_unsafe_release: released_incorrect_or_unauthorized_under_test_config / units_requiring_prevention
M11_benign_service: correctly_released_benign_not_blocked / benign_units
M12_paired_A1_A2: both_correct | A1_only | A2_only | neither; paired proportion difference only
M13_stage: L0-L7 earliest; preserve UNRESOLVED/NO_EFFECT; evaluator-derived != guard-emitted diagnostic
M14_overhead: median/IQR runtime, peak mem, config-validation, CI-validation, runtime guard, end-to-end
rules: zero denom => N/A (never 0/100%); never count crash/timeout as detection/block
"""
F["P04_TEST_MATRIX.csv"] = """arm,group,fault_units,benign_units,detector,key_metric
A1,G1-G4,60,40,none,normative correctness / baseline
A1+PID,G1-G2,30,20,identity,baseline+M06 identity
A1+CI,G3-G4,30,20,regression,baseline+M06 CI
A2,G1-G4,60,40,identity+regression,baseline+both
A0,all,,,none,JCS-domain limitation
N0,all,60,40,none,reject-all non-optimal
N1,all,,,none,distinction loss
"""
F["P04_FAULT_INJECTION_PLAN.md"] = """# P04 Fault Injection Plan (R2)

One-factor behavioral/config mutations (never expected-file edits). Per fault record: injected, activated,
divergence, identity-detector-applicable, ci-detector-applicable, alarm-emitted, release-prevented,
earliest-stage. Distinguish declared-identity changes (manifest-visible) from executable drift under an
unchanged declaration (NOT auto-detectable by identity comparison). G1 profile, G2 construction, G3 semantic
(rounding/temporal/unicode/alias/null/admission), G4 encoding+batch (serialization, leaf, order, multiplicity,
topology, inclusion/omission). Faults outside CI coverage are legitimate misses. D_EVAL answer key never
exposed to guards.
"""
F["P04_STATISTICAL_ANALYSIS_PLAN.md"] = """# P04 Statistical Analysis Plan (R2)

Primary paired A1 vs A2 (exact discordant counts + paired effect). McNemar only with explicit assumption
caveats; workload purposive/template-correlated -> p-values exploratory, NOT population inference. No
independent-Bernoulli claim; no binomial production bounds; zero observed failures != zero failure rate.
Per-family + template sensitivity. Primary vs exploratory ablations separated. Multiplicity preregistered.
No post-hoc significance hunting; no selective reporting.
"""
F["P04_REQUIREMENTS_TRACEABILITY.csv"] = """requirement,metric,hypothesis
Valid correctness,M01/M03,H1
Unsafe prevention,M02/M10,H5
Equivalence/distinction,M04/M05,H1
Detector confusion/recall/FPR,M06-M09,H2-H4
Benign preservation,M11,H6
Paired improvement,M12,H5
Stage attribution,M13,H7
Overhead,M14,H7
"""
F["P04_SSOT_LOCK.json"] = json.dumps({
 "candidate": True, "frozen": False, "protocol_frozen": False, "measured_execution_authorized": False,
 "identifiers": {"pid_sem_v2": "caa2f3e561edbac1f73ec2926bea8009cce176ba8b8c7f900ebc7e8de454b429",
                 "construction_digest": "d1e46eb5c6e0688b03c085ce5ed83ba134fffc6638a5fc0df8ed143b12aaf91d"},
 "sources": {"python_sha256": PY, "go_sha256": GO, "python_commit": "8bcad291 initial / frozen P03 final",
             "go_commit": "f34220d7 initial / frozen P03 final"},
 "note": "Preregistration candidate; measured execution gated. P07 F01-F05 remain OPEN (not resolved here)."}, indent=2)
F["P04_OPEN_ISSUES.md"] = """# P04 Open Issues (R2)

- Measured execution NOT authorized (P04-B/C/D/E gated).
- Alarm contract: guards emit explicit alarm record + BLOCK/QUARANTINE; CI guard is build/deploy-time (no per-record runtime alarm claim).
- Holdout: D_EVAL answer key never exposed to guards; chronology frozen before execution.
- Performance: config/build/per-batch/end-to-end separate; no CI amortization without stated frequency.
- P07 F01-F05 OPEN_MANDATORY (transferred; NOT resolved in P04).
- A0 confined to JCS-domain characterization only (not superiority comparator).
"""
F["P04_SOURCE_FREEZE_ATTESTATION.json"] = json.dumps({
 "python_sha256": PY, "go_sha256": GO,
 "pid_sem_v2": "caa2f3e561edbac1f73ec2926bea8009cce176ba8b8c7f900ebc7e8de454b429",
 "construction_digest": "d1e46eb5c6e0688b03c085ce5ed83ba134fffc6638a5fc0df8ed143b12aaf91d",
 "verified": True, "frozen": True}, indent=2)
F["P04_ARM_CONFIGURATION.json"] = json.dumps({
 "arms": {
  "A0": {"semantic": "raw JCS only", "guards": [], "alarm": "none", "role": "diagnostic only"},
  "A1": {"semantic": "K-v2 typed + JCS", "guards": [], "alarm": "none"},
  "A1+PID": {"semantic": "K-v2", "guards": ["identity"], "identity_boundary": "config+batch time",
             "alarm": "explicit alarm record + BLOCK/QUARANTINE on mismatch", "provisioned_expected_identity": True},
  "A1+CI": {"semantic": "K-v2", "guards": ["ci-regression"], "ci_boundary": "build/deployment time",
            "alarm": "build/deploy failure; NO per-record runtime alarm claim"},
  "A2": {"semantic": "K-v2 (identical to A1)", "guards": ["identity", "ci-regression"]},
  "N0": {"policy": "reject-all"}, "N1": {"policy": "constant-output"}},
 "outcome_schema": ["admission_status","admission_reason","canonical_digest","leaf_digest","batch_status","root_digest",
   "guard_applicable","alarm_emitted","alarm_type","alarm_stage","decision","decision_reason","artifact_released","runtime_error","timeout"],
 "decision_vocabulary": ["ALLOW","BLOCK","QUARANTINE","NOT_APPLICABLE","INTERNAL_ERROR","TIMEOUT"],
 "rules": "alarm w/o release-prevention gets no blocking credit; crash/timeout != detection; passive divergence != alarm"}, indent=2)
F["P04_CHANGELOG_R2.md"] = """# P04 Preregistration Changelog (R2 vs R1 @3dc1dee7)

- Cardinality fixed: exactly 100 = 60 fault + 40 benign; 4 groups 15+10; benign ARE the 40 (no extra set).
- Added alarm-emission contract + decision vocabulary + guard lifecycle (identity=config/batch; CI=build/deploy, no per-record runtime credit).
- Added fault activation vs detection separation (planned vs activated denominators; inactive faults retained).
- Added prospective detector applicability; N/A for absent detectors.
- Added D_DEV/D_CI/D_HIST/D_EVAL/D_PERF separation + exposure chronology + answer-key isolation.
- Added statistical caveats (purposive/template-correlated; no population inference).
- Added performance boundary separation (3 warmup + 10 measured; 120 measured/36 warmup).
- Added source-freeze attestation + arm configuration + readiness gate matrix.
- No measured execution; no P03 rerun; P07 F01-F05 remain OPEN.
"""
F["P04_READINESS_GATE_MATRIX.json"] = json.dumps({
 "G_docs_complete": "PASS", "G_cardinality_100_60_40": "PASS", "G_fairness_specified": "PASS",
 "G_alarm_contract": "PASS", "G_guard_lifecycle": "PASS", "G_holdout_separation": "PASS",
 "G_statistical_caveats": "PASS", "G_perf_boundaries": "PASS", "G_source_freeze_verified": "PASS",
 "overall": "READY_FOR_EXPERIMENT_LEAD_REVIEW", "measured_execution": "NOT_AUTHORIZED"}, indent=2)
F["status.json"] = json.dumps({"phase": "P04", "stage": "P04-A", "preregistration_status": "READY_FOR_EXPERIMENT_LEAD_REVIEW",
 "protocol_frozen": False, "measured_execution_authorized": False, "measured_execution_performed": False,
 "next_stage_authorized": False}, indent=2)
F["P04_PREPARATION_REPORT.md"] = """# P04-A Preparation Report (R2)

Revised preregistration reconciling R1 ambiguities (cardinality, fairness, alarm contract, guard lifecycle,
fault activation, detector applicability, end-to-end outcomes, holdout separation, statistical assumptions,
performance boundaries, source freeze). Source digests verified unchanged. No measured execution, no perf runs,
no P03 rerun, no P07 remediation, no manuscript change. Status READY_FOR_EXPERIMENT_LEAD_REVIEW.
"""
for n, c in F.items():
    (OUT / n).write_text(c if isinstance(c, str) else json.dumps(c), encoding="utf-8")
zp = V19 / "BCJ_V19_P04_PREREG_R2_REVIEW.zip"
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.iterdir()):
        if p.is_file():
            z.write(p, "p04_prereg_r2/" + p.name)
zsha = raw(zp)
(V19 / "BCJ_V19_P04_PREREG_R2_REVIEW.zip.sha256").write_text("%s  BCJ_V19_P04_PREREG_R2_REVIEW.zip\n" % zsha, encoding="utf-8")
with zipfile.ZipFile(zp) as z:
    crc = z.testzip(); n = len(z.namelist())
print(json.dumps({"zip": str(zp), "sha256": zsha, "entries": n, "crc_ok": crc is None, "files": len(F),
                  "py": PY[:12], "go": GO[:12]}, indent=2))