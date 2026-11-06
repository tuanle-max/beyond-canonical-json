//! Property tests for the oracle (P01.1 §4.2) plus the CLI contract (§3.1) and the five negative
//! controls of `business_rules.md` §4 (acceptance B5).
//!
//! S2: a reflexivity/symmetry failure must stop the task with a counterexample, so the properties
//! rely on `proptest`'s default shrinking + regression file.

use std::process::Command;

use boo::{
    equivalent, equivalent_extended, BeneficiaryCode, BillPeriod, Channel, Commitment,
    ExtendedRecord, FacultyCode, IdemKey, Metadata, MeterId, ObligationRef, Record, Semester,
    SourceSeq, Status, Timestamp, UniversityId, UtilityType, Verdict,
};
use proptest::prelude::*;

const HEX: &str = "[0-9a-f]{64}";

fn complete_metadata() -> Metadata {
    Metadata {
        unit: Some("minor_units".to_string()),
        tz: Some("UTC".to_string()),
        schema_version: Some("1.0".to_string()),
    }
}

/// A record with every mandatory field present, so reflexivity is expected to hold (§6).
#[allow(clippy::too_many_arguments)]
fn complete_record(
    idem_key: String,
    source_seq: u32,
    beneficiary: String,
    obligation: Option<String>,
    h_payer: String,
    h_amount: String,
    channel: usize,
    timestamp_ms: i64,
    status: usize,
    auth_tag: String,
) -> Record {
    let channels = [Channel::BankApi, Channel::EwalletCallback, Channel::ReconFile, Channel::Manual];
    let statuses = [Status::Countersigned, Status::Provisional, Status::Disputed];
    Record {
        idem_key: Some(IdemKey::new(idem_key).expect("non-empty")),
        source_seq: Some(SourceSeq::new(i64::from(source_seq % 1_000_000) + 1).expect(">= 1")),
        beneficiary_code: Some(BeneficiaryCode::new(beneficiary).expect("non-empty")),
        obligation_ref: obligation.map(|value| ObligationRef::new(value).expect("non-empty")),
        h_payer: Some(Commitment::from_hex("h_payer", &h_payer).expect("hex64")),
        h_amount: Some(Commitment::from_hex("h_amount", &h_amount).expect("hex64")),
        channel: Some(channels[channel % channels.len()]),
        timestamp: Some(Timestamp::from_epoch_ms(timestamp_ms)),
        status: Some(statuses[status % statuses.len()]),
        ingestion_auth_tag: Some(Commitment::from_hex("ingestion_auth_tag", &auth_tag).expect("hex64")),
        metadata: complete_metadata(),
    }
}

fn arb_record() -> impl Strategy<Value = Record> {
    (
        "[a-z0-9]{1,16}",
        any::<u32>(),
        "[A-Z-]{3,12}",
        prop::option::of("[A-Z]{2,6}-[0-9]{2,6}"),
        HEX,
        HEX,
        0usize..4,
        any::<i64>(),
        0usize..3,
        HEX,
        any::<bool>(),
    )
        .prop_map(|(idem, seq, beneficiary, obligation, payer, amount, channel, ts, status, tag, drop_meta)| {
            let mut record = complete_record(
                idem, seq, beneficiary, obligation, payer, amount, channel, ts, status, tag,
            );
            if drop_meta {
                // §5: dropping business metadata must yield Abstain, never Eq.
                record.metadata = Metadata::default();
            }
            record
        })
}

proptest! {
    #![proptest_config(ProptestConfig { cases: 256, ..ProptestConfig::default() })]

    /// §4.2 reflexivity — a complete record is Eq to itself.
    #[test]
    fn reflexivity_holds_for_complete_records(record in arb_record()) {
        // §5 is part of the spec: a record without business metadata is Abstain, not Eq.
        prop_assume!(record.metadata.missing().is_empty());
        let verdict = equivalent(&record, &record);
        prop_assert_eq!(verdict, Verdict::Eq);
    }

    /// §4.2 symmetry — swapping the operands never changes the verdict.
    #[test]
    fn symmetry_holds(a in arb_record(), b in arb_record()) {
        let forward = equivalent(&a, &b);
        let backward = equivalent(&b, &a);
        prop_assert_eq!(forward.code(), backward.code());
        // Abstention lists are sorted, so the whole verdict is symmetric, not just its class.
        prop_assert_eq!(forward, backward);
    }

    /// §6: a difference in a single mandatory/optional field forces Neq, never Eq.
    #[test]
    fn single_field_mutation_is_never_eq(a in arb_record(), field in 0usize..10) {
        let mut b = a.clone();
        match field {
            0 => b.idem_key = Some(IdemKey::new("mutated-idem-key").expect("non-empty")),
            1 => b.source_seq = Some(SourceSeq::new(999_999).expect(">= 1")),
            2 => b.beneficiary_code = Some(BeneficiaryCode::new("MUTATED").expect("non-empty")),
            3 => b.h_payer = Some(Commitment::from_hex("h_payer", &"1".repeat(64)).expect("hex64")),
            4 => b.h_amount = Some(Commitment::from_hex("h_amount", &"2".repeat(64)).expect("hex64")),
            5 => b.channel = Some(Channel::Manual),
            6 => b.timestamp = Some(Timestamp::from_epoch_ms(i64::MAX)),
            7 => b.status = Some(Status::Disputed),
            8 => {
                b.ingestion_auth_tag =
                    Some(Commitment::from_hex("ingestion_auth_tag", &"3".repeat(64)).expect("hex64"))
            }
            _ => b.obligation_ref = Some(ObligationRef::new("MUTATED-INV").expect("non-empty")),
        }
        if a == b {
            // The mutation happened to be a no-op: the field already held that value.
            return Ok(());
        }
        let verdict = equivalent(&a, &b);
        prop_assert_ne!(verdict.code(), "Eq");
    }
}

// -------------------------------------------------------------------------------------------
// §4 negative controls (acceptance B5) and §5 abstention coverage
// -------------------------------------------------------------------------------------------

fn base_record() -> Record {
    complete_record(
        "evt-2026-0001".to_string(),
        42,
        "SSC-HN-001".to_string(),
        Some("INV-2026-0007".to_string()),
        "a".repeat(64),
        "b".repeat(64),
        0,
        1_778_751_067_000,
        0,
        "c".repeat(64),
    )
}

#[test]
fn negative_controls_never_collapse() {
    let base = base_record();

    // NC1 — amount differs.
    let mut nc1 = base.clone();
    nc1.h_amount = Some(Commitment::from_hex("h_amount", &"d".repeat(64)).unwrap());
    // NC2 — payer commitment input differs.
    let mut nc2 = base.clone();
    nc2.h_payer = Some(Commitment::from_hex("h_payer", &"e".repeat(64)).unwrap());
    // NC3 — beneficiary differs.
    let mut nc3 = base.clone();
    nc3.beneficiary_code = Some(BeneficiaryCode::new("SSC-HN-002").unwrap());
    // NC4 — status differs.
    let mut nc4 = base.clone();
    nc4.status = Some(Status::Disputed);
    // NC5 — timestamp differs by more than one second.
    let mut nc5 = base.clone();
    nc5.timestamp = Some(Timestamp::from_epoch_ms(base.timestamp.unwrap().epoch_ms() + 5_000));

    for (label, other) in [("NC1", nc1), ("NC2", nc2), ("NC3", nc3), ("NC4", nc4), ("NC5", nc5)] {
        let verdict = equivalent(&base, &other);
        assert_eq!(verdict.code(), "Neq", "{label} collapsed under P1: {verdict:?}");
        assert_eq!(verdict, equivalent(&other, &base), "{label} is asymmetric");
    }
}

fn extended_with_period(record: Record, period: &str) -> ExtendedRecord {
    ExtendedRecord {
        record,
        semester: Some(Semester::new("2026-1").unwrap()),
        faculty_code: Some(FacultyCode::new("FEE").unwrap()),
        university_id: Some(UniversityId::new("UNI-0007").unwrap()),
        meter_id: Some(MeterId::new("MTR00A17").unwrap()),
        bill_period: BillPeriod::new(period).ok(),
        utility_type: Some(UtilityType::Electricity),
    }
}

#[test]
fn abstain_conditions_are_covered() {
    let base = base_record();

    // §5: missing unit / tz / schema_version.
    for label in ["unit", "tz", "schema_version"] {
        let mut other = base.clone();
        match label {
            "unit" => other.metadata.unit = None,
            "tz" => other.metadata.tz = None,
            _ => other.metadata.schema_version = None,
        }
        let verdict = equivalent(&base, &other);
        assert_eq!(verdict.code(), "Abstain", "{label} missing must abstain");
        assert!(verdict.reason_text().starts_with("INSUFFICIENT_METADATA:"));
    }

    // §2: a missing mandatory field abstains instead of guessing.
    let mut missing_status = base.clone();
    missing_status.status = None;
    assert_eq!(equivalent(&base, &missing_status).code(), "Abstain");

    // §2 (e9): a missing domain field abstains.
    let complete = extended_with_period(base.clone(), "2026-05");
    assert_eq!(equivalent_extended(&complete, &complete), Verdict::Eq);

    let mut no_meter = complete.clone();
    no_meter.meter_id = None;
    let verdict = equivalent_extended(&complete, &no_meter);
    assert_eq!(verdict.code(), "Abstain");
    assert!(verdict.reason_text().contains("meter_id"));
}

#[test]
fn m7_bill_period_is_enforced() {
    let base = base_record();
    // timestamp year is 2026 ⇒ the admissible window is [2025, 2026].
    let inside = extended_with_period(base.clone(), "2025-12");
    assert_eq!(equivalent_extended(&inside, &inside), Verdict::Eq);

    // Both sides carry 2024-05: the domain fields agree, so only the §3 M7 rule can fire.
    let outside_a = extended_with_period(base.clone(), "2024-05");
    let outside_b = extended_with_period(base.clone(), "2024-05");
    let verdict = equivalent_extended(&outside_a, &outside_b);
    assert_eq!(verdict.code(), "Neq");
    assert_eq!(verdict.reason_text(), "CROSS_FIELD_VIOLATION: M7+bill_period");

    // Control: differing bill_period values are reported as a field mismatch, not as M7.
    let other_period = extended_with_period(base, "2026-05");
    let field_verdict = equivalent_extended(&other_period, &inside);
    assert_eq!(field_verdict.reason_text(), "FIELD_MISMATCH: bill_period");
}


// -------------------------------------------------------------------------------------------
// Parse rejections (§1.2, §4.2) — library level and through the CLI (exit code 3)
// -------------------------------------------------------------------------------------------

#[test]
fn invalid_records_are_rejected_by_the_parser() {
    // K-12 core fields.
    let invalid_k12 = [
        serde_json::json!({"h_amount": "not-hex"}),
        serde_json::json!({"h_amount": "ABC"}),
        serde_json::json!({"h_payer": "0".repeat(63)}),
        serde_json::json!({"idem_key": ""}),
        serde_json::json!({"source_seq": -1}),
        serde_json::json!({"source_seq": "one"}),
        serde_json::json!({"channel": "carrier_pigeon"}),
        serde_json::json!({"timestamp": "11/03"}),
    ];
    for value in invalid_k12 {
        let parsed: Result<Record, _> = serde_json::from_value(value.clone());
        assert!(parsed.is_err(), "parser accepted an invalid k12 record: {value}");
    }

    // E9 domain fields.
    let invalid_e9 = [
        serde_json::json!({"semester": "2026-3"}),
        serde_json::json!({"faculty_code": "fe"}),
        serde_json::json!({"university_id": "UNI-7"}),
        serde_json::json!({"meter_id": "MTR00A1"}),
        serde_json::json!({"bill_period": "2026-5"}),
        serde_json::json!({"utility_type": "gas"}),
    ];
    for value in invalid_e9 {
        let parsed: Result<ExtendedRecord, _> = serde_json::from_value(value.clone());
        assert!(parsed.is_err(), "parser accepted an invalid e9 record: {value}");
    }
}

fn boo_cli() -> Command {
    Command::new(env!("CARGO_BIN_EXE_boo"))
}

fn write_pair(dir: &std::path::Path, body: &str) -> std::path::PathBuf {
    let path = dir.join("pair.json");
    std::fs::write(&path, body).expect("write pair file");
    path
}

#[test]
fn cli_exit_codes_follow_the_contract() {
    let dir = std::env::temp_dir().join("boo_cli_contract");
    std::fs::create_dir_all(&dir).expect("temp dir");

    let base = serde_json::json!({
        "idem_key": "evt-2026-0001",
        "source_seq": 42,
        "beneficiary_code": "SSC-HN-001",
        "obligation_ref": "INV-2026-0007",
        "h_payer": "a".repeat(64),
        "h_amount": "b".repeat(64),
        "channel": "bank_api",
        "timestamp": 1_778_751_067_000i64,
        "status": "PAID",
        "ingestion_auth_tag": "c".repeat(64),
        "metadata": {"unit": "minor_units", "tz": "UTC", "schema_version": "1.0"}
    });
    let mut mutated = base.clone();
    mutated["status"] = serde_json::json!("DISPUTED");
    let mut abstaining = base.clone();
    abstaining["metadata"]["unit"] = serde_json::Value::Null;
    let base_snapshot = base.clone();

    // Eq → 0
    let eq_pair = write_pair(&dir, &serde_json::json!({"a": base, "b": base}).to_string());
    let output = boo_cli().args(["check", "--schema", "k12", "--pair"]).arg(&eq_pair).output().expect("run boo");
    assert_eq!(output.status.code(), Some(0), "stderr: {}", String::from_utf8_lossy(&output.stderr));
    let body: serde_json::Value = serde_json::from_slice(&output.stdout).expect("json output");
    assert_eq!(body["verdict"], "Eq");

    // Neq → 1
    let neq_pair = write_pair(&dir, &serde_json::json!({"a": base, "b": mutated}).to_string());
    let output = boo_cli().args(["check", "--schema", "k12", "--pair"]).arg(&neq_pair).output().expect("run boo");
    assert_eq!(output.status.code(), Some(1));
    let body: serde_json::Value = serde_json::from_slice(&output.stdout).expect("json output");
    assert_eq!(body["verdict"], "Neq");
    assert_eq!(body["reason"], "FIELD_MISMATCH: status");

    // Abstain → 2
    let abstain_pair =
        write_pair(&dir, &serde_json::json!({"a": base, "b": abstaining}).to_string());
    let output =
        boo_cli().args(["check", "--schema", "k12", "--pair"]).arg(&abstain_pair).output().expect("run boo");
    assert_eq!(output.status.code(), Some(2));
    let body: serde_json::Value = serde_json::from_slice(&output.stdout).expect("json output");
    assert_eq!(body["verdict"], "Abstain");
    assert!(body["reason"].as_str().unwrap().starts_with("INSUFFICIENT_METADATA:"));

    // Parse error → 3 (never Eq)
    let broken = write_pair(&dir, "{\"a\": {\"h_amount\": \"zz\"}, \"b\": {}}");
    let output = boo_cli().args(["check", "--schema", "k12", "--pair"]).arg(&broken).output().expect("run boo");
    assert_eq!(output.status.code(), Some(3));
    let body: serde_json::Value = serde_json::from_slice(&output.stdout).expect("json output");
    assert_ne!(body["verdict"], "Eq");

    // Unknown schema → 3
    let output = boo_cli().args(["check", "--schema", "k9", "--pair"]).arg(&eq_pair).output().expect("run boo");
    assert_eq!(output.status.code(), Some(3));

    // P01.1b: a status outside the ratified alias table is Neq (exit 1) with reason StatusUnknown.
    let mut unknown_status = base_snapshot.clone();
    unknown_status["status"] = serde_json::json!("MYSTERY");
    let unknown_pair =
        write_pair(&dir, &serde_json::json!({"a": base_snapshot, "b": unknown_status}).to_string());
    let output = boo_cli().args(["check", "--schema", "k12", "--pair"]).arg(&unknown_pair).output().expect("run boo");
    assert_eq!(output.status.code(), Some(1), "unknown status must be Neq, not a parse error");
    let body: serde_json::Value = serde_json::from_slice(&output.stdout).expect("json output");
    assert_eq!(body["verdict"], "Neq");
    assert_eq!(body["reason"], "StatusUnknown");

    // P01.1b: a record carrying `schema` is a schema error (exit 3), because the envelope owns it.
    let with_schema = write_pair(
        &dir,
        "{\"a\": {\"idem_key\": \"evt-1\", \"schema\": \"k12\"}, \"b\": {}}",
    );
    let output = boo_cli().args(["check", "--schema", "k12", "--pair"]).arg(&with_schema).output().expect("run boo");
    assert_eq!(output.status.code(), Some(3));
    let body: serde_json::Value = serde_json::from_slice(&output.stdout).expect("json output");
    assert_ne!(body["verdict"], "Eq");

    // Missing arguments → 3
    let output = boo_cli().args(["check"]).output().expect("run boo");
    assert_eq!(output.status.code(), Some(3));
}

