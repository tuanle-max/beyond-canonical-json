//! Equivalence oracle — `business_rules.md` §3 (cross-field), §5 (abstention), §6 (definition).
//!
//! Order of evaluation (documented so the Lead can audit it in one glance):
//!
//! 1. **Abstain** if the business metadata is insufficient (§5) — `unit`, `tz`, `schema_version`.
//! 2. **Abstain** if a field that must be compared is *absent* on either side (§2 maps "missing"
//!    to ABSTAIN, so absence is never guessed into equality).
//! 3. **Neq** as soon as one mandatory/optional field differs in canonical form (§6).
//! 4. **Neq** if a cross-field rule (§3) is violated on either record.
//! 5. Otherwise **Eq**.
//!
//! CR-0007 items (provisional interpretations, Lead review pending): the one-second timestamp
//! tolerance implied by NC5 (§4); the status alias table (`paid` → `COUNTERSIGNED`,
//! case-insensitive); treating `unit`/`tz`/`schema_version` as the only business metadata.

use crate::types::{BillPeriod, ExtendedRecord, Record, Timestamp};

/// CR-0007(4), Lead decision 2026-11-07: two timestamps at most this far apart are equal (§4 NC5).
/// A difference strictly greater than the tolerance is a `Neq` on `timestamp`.
pub const TIMESTAMP_TOLERANCE_MS: i64 = 1_000;

/// Why two records are not equivalent.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum NeqReason {
    /// A single field differs in canonical form. `field` is the schema property name.
    Field { field: &'static str },
    /// A cross-field rule of §3 is violated.
    CrossField { rule: &'static str },
}

/// Why the oracle refuses to decide.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum AbstainReason {
    /// §5 `INSUFFICIENT_METADATA`; `missing` lists the absent metadata / field names.
    InsufficientMetadata { missing: Vec<&'static str> },
}

/// §6 verdict.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Verdict {
    Eq,
    Neq { reason: NeqReason },
    Abstain { reason: AbstainReason },
}

impl Verdict {
    /// `"Eq"` / `"Neq"` / `"Abstain"` (CLI contract, §3.1).
    pub fn code(&self) -> &'static str {
        match self {
            Verdict::Eq => "Eq",
            Verdict::Neq { .. } => "Neq",
            Verdict::Abstain { .. } => "Abstain",
        }
    }

    /// Machine-readable reason; `INSUFFICIENT_METADATA: …` for abstentions (§5).
    pub fn reason_text(&self) -> String {
        match self {
            Verdict::Eq => String::new(),
            Verdict::Neq { reason } => match reason {
                NeqReason::Field { field } => format!("FIELD_MISMATCH: {field}"),
                NeqReason::CrossField { rule } => format!("CROSS_FIELD_VIOLATION: {rule}"),
            },
            Verdict::Abstain { reason } => match reason {
                AbstainReason::InsufficientMetadata { missing } => {
                    format!("INSUFFICIENT_METADATA: {}", missing.join(","))
                }
            },
        }
    }
}

/// §3 M7: `bill_period` year must lie in `[timestamp.year − 1, timestamp.year]`.
fn m7_violated(timestamp: Option<Timestamp>, bill_period: Option<&BillPeriod>) -> bool {
    match (timestamp, bill_period) {
        (Some(ts), Some(period)) => {
            let year = ts.year();
            period.year() < year - 1 || period.year() > year
        }
        _ => false,
    }
}

fn abstain(missing: Vec<&'static str>) -> Verdict {
    Verdict::Abstain { reason: AbstainReason::InsufficientMetadata { missing } }
}

fn neq(field: &'static str) -> Verdict {
    Verdict::Neq { reason: NeqReason::Field { field } }
}

/// Compares the K-12 core fields; `Ok(())` when they compare equal, a terminal verdict otherwise.
fn compare_core(a: &Record, b: &Record) -> Result<(), Verdict> {
    // 1. §5 metadata sufficiency (unit, timezone, schema version).
    let mut missing: Vec<&'static str> = a.metadata.missing();
    for field in b.metadata.missing() {
        if !missing.contains(&field) {
            missing.push(field);
        }
    }
    if !missing.is_empty() {
        // Sorted so that `equivalent(a, b)` and `equivalent(b, a)` are byte-identical verdicts.
        missing.sort_unstable();
        missing.dedup();
        return Err(abstain(missing));
    }

    // 2./3. mandatory fields — absence on either side ⇒ ABSTAIN (§2), difference ⇒ Neq (§6).
    macro_rules! mandatory {
        ($field:ident, $label:literal) => {
            match (&a.$field, &b.$field) {
                (Some(left), Some(right)) => {
                    if left != right {
                        return Err(neq($label));
                    }
                }
                _ => return Err(abstain(vec![$label])),
            }
        };
    }
    mandatory!(idem_key, "idem_key");
    mandatory!(source_seq, "source_seq");
    mandatory!(beneficiary_code, "beneficiary_code");
    mandatory!(h_payer, "h_payer");
    mandatory!(h_amount, "h_amount");
    mandatory!(channel, "channel");
    mandatory!(status, "status");
    mandatory!(ingestion_auth_tag, "ingestion_auth_tag");

    // timestamp: §4 NC5 — more than one second apart is a Neq, otherwise equal.
    // Saturating arithmetic: a hostile `i64::MAX` timestamp must not overflow (found by
    // `single_field_mutation_is_never_eq`).
    match (a.timestamp, b.timestamp) {
        (Some(left), Some(right)) => {
            let delta = left.epoch_ms().saturating_sub(right.epoch_ms()).unsigned_abs();
            if delta > TIMESTAMP_TOLERANCE_MS.unsigned_abs() {
                return Err(neq("timestamp"));
            }
        }
        _ => return Err(abstain(vec!["timestamp"])),
    }

    // optional (§6): both absent, or both present and equal.
    match (&a.obligation_ref, &b.obligation_ref) {
        (None, None) => {}
        (Some(left), Some(right)) if left == right => {}
        _ => return Err(neq("obligation_ref")),
    }

    Ok(())
}

/// K-12 equivalence (§6).
pub fn equivalent(a: &Record, b: &Record) -> Verdict {
    compare_core(a, b).err().unwrap_or(Verdict::Eq)
}

/// E9 equivalence: core rules plus the six domain fields and the M7/`bill_period` cross-field rule.
pub fn equivalent_extended(a: &ExtendedRecord, b: &ExtendedRecord) -> Verdict {
    if let Err(verdict) = compare_core(&a.record, &b.record) {
        return verdict;
    }

    macro_rules! domain {
        ($field:ident, $label:literal) => {
            match (&a.$field, &b.$field) {
                (Some(left), Some(right)) => {
                    if left != right {
                        return neq($label);
                    }
                }
                // §2: "ABSTAIN when missing on e9" — absence prevents a decision.
                _ => return abstain(vec![$label]),
            }
        };
    }
    domain!(semester, "semester");
    domain!(faculty_code, "faculty_code");
    domain!(university_id, "university_id");
    domain!(meter_id, "meter_id");
    domain!(bill_period, "bill_period");
    domain!(utility_type, "utility_type");

    if m7_violated(a.record.timestamp, a.bill_period.as_ref())
        || m7_violated(b.record.timestamp, b.bill_period.as_ref())
    {
        return Verdict::Neq { reason: NeqReason::CrossField { rule: "M7+bill_period" } };
    }

    Verdict::Eq
}

