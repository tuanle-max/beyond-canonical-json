//! Runs the manual golden set through the oracle (P01.1 §4.1, acceptance B1).
//!
//! The file `tests/golden_set.json` is authored by the **Lead** (50 Eq + 50 Neq/Abstain). The ten
//! pairs currently committed are agent placeholders that exercise the documented rules; the
//! completeness gate (`golden_set_is_complete`) is `#[ignore]`d until the Lead fills the file.

use std::collections::BTreeMap;

use boo::{equivalent, equivalent_extended, ExtendedRecord, Record, Verdict};
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct Pair {
    id: String,
    schema: String,
    expect: String,
    #[serde(default)]
    labels: Vec<String>,
    a: serde_json::Value,
    b: serde_json::Value,
}

#[derive(Debug, Deserialize)]
struct GoldenSet {
    version: String,
    status: String,
    #[serde(default)]
    rules_version: String,
    pairs: Vec<Pair>,
}

fn load() -> GoldenSet {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/golden_set.json");
    let raw = std::fs::read_to_string(path).expect("tests/golden_set.json must exist");
    serde_json::from_str(&raw).expect("tests/golden_set.json must match the Pair schema")
}

fn verdict_for(pair: &Pair) -> Verdict {
    match pair.schema.as_str() {
        "k12" => {
            let a: Record = serde_json::from_value(pair.a.clone())
                .unwrap_or_else(|error| panic!("pair {} side a is not a valid k12 record: {error}", pair.id));
            let b: Record = serde_json::from_value(pair.b.clone())
                .unwrap_or_else(|error| panic!("pair {} side b is not a valid k12 record: {error}", pair.id));
            equivalent(&a, &b)
        }
        "e9" => {
            let a: ExtendedRecord = serde_json::from_value(pair.a.clone())
                .unwrap_or_else(|error| panic!("pair {} side a is not a valid e9 record: {error}", pair.id));
            let b: ExtendedRecord = serde_json::from_value(pair.b.clone())
                .unwrap_or_else(|error| panic!("pair {} side b is not a valid e9 record: {error}", pair.id));
            equivalent_extended(&a, &b)
        }
        other => panic!("pair {} declares unknown schema {other:?}", pair.id),
    }
}

#[test]
fn golden_set_verdicts_match() {
    let set = load();
    assert!(matches!(set.status.as_str(), "placeholder" | "final"), "unknown status {}", set.status);

    let mut counts: BTreeMap<String, usize> = BTreeMap::new();
    let mut eq = 0usize;
    let mut negative = 0usize;
    let mut abstain_reasons: Vec<String> = Vec::new();

    for pair in &set.pairs {
        let verdict = verdict_for(pair);
        assert_eq!(
            verdict.code(),
            pair.expect,
            "pair {} ({}) expected {} but got {} — labels: {:?}",
            pair.id,
            set.version,
            pair.expect,
            verdict.code(),
            pair.labels
        );
        *counts.entry(verdict.code().to_string()).or_default() += 1;
        if verdict.code() == "Eq" {
            eq += 1;
        } else {
            negative += 1;
        }
        if let Verdict::Abstain { .. } = verdict {
            abstain_reasons.push(verdict.reason_text());
        }
    }

    eprintln!(
        "golden_set: version={} status={} rules={} pairs={} eq={} negative={} verdicts={:?}",
        set.version,
        set.status,
        set.rules_version,
        set.pairs.len(),
        eq,
        negative,
        counts
    );

    // §5: an abstention must always carry INSUFFICIENT_METADATA, never a guessed verdict.
    for reason in &abstain_reasons {
        assert!(
            reason.starts_with("INSUFFICIENT_METADATA:"),
            "abstention without the §5 reason code: {reason}"
        );
    }
}

/// B1 gate: 50 Eq + 50 Neq/Abstain authored by the Lead.
///
/// Run with `cargo test -- --ignored golden_set_is_complete` once the Lead has filled the file.
#[test]
#[ignore = "B1 gate: requires the Lead-authored 50 Eq + 50 Neq/Abstain pairs"]
fn golden_set_is_complete() {
    let set = load();
    assert_eq!(set.status, "final", "golden set is still {}", set.status);
    let eq = set.pairs.iter().filter(|p| p.expect == "Eq").count();
    let negative = set.pairs.len() - eq;
    assert_eq!(eq, 50, "expected 50 Eq pairs");
    assert_eq!(negative, 50, "expected 50 Neq/Abstain pairs");
    let ids: std::collections::BTreeSet<&str> = set.pairs.iter().map(|p| p.id.as_str()).collect();
    assert_eq!(ids.len(), set.pairs.len(), "pair ids must be unique");
}
