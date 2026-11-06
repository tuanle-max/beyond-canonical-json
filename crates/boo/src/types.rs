//! Typed business objects and validated parsing (P01.1 §1 / `docs/business_rules.md` §2).
//!
//! Parsing rejects only *present but invalid* values. A **missing** field is not a parse error:
//! `business_rules.md` §2 lists missing (mandatory) fields as an ABSTAIN condition, so `Record`
//! keeps them as `Option<...>` and `equiv::equivalent` decides between `Eq`, `Neq` and `Abstain`.
//!
//! Every rule below cites its row of §2. Where §2 is silent, the code is marked `CR-0007` and the
//! interpretation is listed in `TASK_REPORT_P01_1.md` for Lead review (B4: no merge without review).

use std::fmt;
use std::sync::OnceLock;

use regex::Regex;
use serde::{Deserialize, Deserializer};

/// §2 `idem_key`: non-empty, at most 256 characters.
pub const MAX_IDEM_KEY_LEN: usize = 256;
/// §2 `h_payer` / `h_amount` / `ingestion_auth_tag`: 64 hex characters (SHA-256).
pub const HEX64_LEN: usize = 64;

/// Every way a *present* value can violate §2 / §3. Missing values are handled as ABSTAIN.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum RejectReason {
    IdemKeyEmpty,
    IdemKeyTooLong { len: usize },
    SourceSeqNotInteger { raw: String },
    SourceSeqBelowOne { value: i64 },
    BeneficiaryCodeEmpty,
    ObligationRefEmpty,
    CommitmentMalformed { field: &'static str, raw: String },
    ChannelUnknown { raw: String },
    TimestampMissingTimezone { raw: String },
    TimestampAmbiguous { raw: String },
    StatusUnknown { raw: String },
    DomainFieldMalformed { field: &'static str, raw: String },
    BillPeriodYearOutOfRange { bill_period: String, timestamp_year: i32 },
    /// A top-level key that the schema does not define (P01.1b: the envelope owns `schema`).
    SchemaUnknown { field: String },
}

impl fmt::Display for RejectReason {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            RejectReason::IdemKeyEmpty => write!(f, "idem_key: empty"),
            RejectReason::IdemKeyTooLong { len } => {
                write!(f, "idem_key: {len} chars > {MAX_IDEM_KEY_LEN}")
            }
            RejectReason::SourceSeqNotInteger { raw } => {
                write!(f, "source_seq: not an integer ({raw})")
            }
            RejectReason::SourceSeqBelowOne { value } => write!(f, "source_seq: {value} < 1"),
            RejectReason::BeneficiaryCodeEmpty => write!(f, "beneficiary_code: empty"),
            RejectReason::ObligationRefEmpty => write!(f, "obligation_ref: empty"),
            RejectReason::CommitmentMalformed { field, raw } => {
                write!(f, "{field}: not 64 lowercase hex ({raw})")
            }
            RejectReason::ChannelUnknown { raw } => write!(f, "channel: unknown value ({raw})"),
            RejectReason::TimestampMissingTimezone { raw } => {
                write!(f, "timestamp: {raw} carries no timezone and no tz metadata")
            }
            RejectReason::TimestampAmbiguous { raw } => {
                write!(f, "timestamp: format ambiguous ({raw})")
            }
            RejectReason::StatusUnknown { raw } => write!(f, "status: unknown value ({raw})"),
            RejectReason::DomainFieldMalformed { field, raw } => {
                write!(f, "{field}: does not match the §2 pattern ({raw})")
            }
            RejectReason::BillPeriodYearOutOfRange { bill_period, timestamp_year } => write!(
                f,
                "bill_period {bill_period} outside [{} .. {timestamp_year}] (§3 M7)",
                timestamp_year - 1
            ),
            RejectReason::SchemaUnknown { field } => write!(
                f,
                "schema: unknown top-level field {field:?} (the pair envelope owns `schema`)"
            ),
        }
    }
}

impl std::error::Error for RejectReason {}

fn re_hex64() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new("^[0-9a-f]{64}$").expect("hex64 regex"))
}

fn re_compiled(pattern: &'static str) -> &'static Regex {
    // Patterns are compile-time constants, so a compile failure is a programming error.
    static CACHE: OnceLock<std::sync::Mutex<std::collections::HashMap<&'static str, &'static Regex>>> =
        OnceLock::new();
    let cache = CACHE.get_or_init(|| std::sync::Mutex::new(std::collections::HashMap::new()));
    let mut guard = cache.lock().expect("regex cache poisoned");
    if let Some(existing) = guard.get(pattern) {
        return existing;
    }
    let compiled: &'static Regex = Box::leak(Box::new(Regex::new(pattern).expect("static pattern")));
    guard.insert(pattern, compiled);
    compiled
}


// ---------------------------------------------------------------------------------------------
// Primitives (§2)
// ---------------------------------------------------------------------------------------------

/// §2 `idem_key`: string, non-empty, ≤ 256 chars.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct IdemKey(String);

impl IdemKey {
    pub fn new(raw: impl Into<String>) -> Result<Self, RejectReason> {
        let raw = raw.into();
        if raw.is_empty() {
            return Err(RejectReason::IdemKeyEmpty);
        }
        if raw.chars().count() > MAX_IDEM_KEY_LEN {
            return Err(RejectReason::IdemKeyTooLong { len: raw.chars().count() });
        }
        Ok(IdemKey(raw))
    }
    pub fn as_str(&self) -> &str {
        &self.0
    }
}

/// §2 `source_seq`: integer ≥ 1.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct SourceSeq(u64);

impl SourceSeq {
    pub fn new(value: i64) -> Result<Self, RejectReason> {
        if value < 1 {
            return Err(RejectReason::SourceSeqBelowOne { value });
        }
        Ok(SourceSeq(value as u64))
    }
    pub fn get(self) -> u64 {
        self.0
    }
}

/// §2 `beneficiary_code`: string, non-empty.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct BeneficiaryCode(String);

impl BeneficiaryCode {
    pub fn new(raw: impl Into<String>) -> Result<Self, RejectReason> {
        let raw = raw.into();
        if raw.is_empty() {
            return Err(RejectReason::BeneficiaryCodeEmpty);
        }
        Ok(BeneficiaryCode(raw))
    }
    pub fn as_str(&self) -> &str {
        &self.0
    }
}

/// §2 `obligation_ref`: string, non-empty when present; **optional** (M3: missing ⇒ absent).
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct ObligationRef(String);

impl ObligationRef {
    pub fn new(raw: impl Into<String>) -> Result<Self, RejectReason> {
        let raw = raw.into();
        if raw.is_empty() {
            return Err(RejectReason::ObligationRefEmpty);
        }
        Ok(ObligationRef(raw))
    }
    pub fn as_str(&self) -> &str {
        &self.0
    }
}

/// §2 `h_payer` / `h_amount` / `ingestion_auth_tag`: 64 lowercase hex chars.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub struct Commitment([u8; 32]);

impl Commitment {
    pub fn from_hex(field: &'static str, raw: &str) -> Result<Self, RejectReason> {
        // CR-0007(7), Lead 2026-11-07: strict — exactly 64 lowercase hex characters, no `0x` prefix.
        if raw.len() != HEX64_LEN || !re_hex64().is_match(raw) {
            return Err(RejectReason::CommitmentMalformed { field, raw: raw.to_string() });
        }
        let mut out = [0u8; 32];
        for (i, byte) in out.iter_mut().enumerate() {
            *byte = u8::from_str_radix(&raw[i * 2..i * 2 + 2], 16)
                .expect("validated by the hex64 regex");
        }
        Ok(Commitment(out))
    }
    pub fn as_bytes(&self) -> &[u8; 32] {
        &self.0
    }
    pub fn to_hex(self) -> String {
        let mut s = String::with_capacity(HEX64_LEN);
        for byte in self.0 {
            s.push_str(&format!("{byte:02x}"));
        }
        s
    }
}

/// §2 `timestamp`: UTC epoch milliseconds.
///
/// CR-0007: the input may be an integer (epoch ms) or an RFC 3339 string. A string without an
/// offset is accepted only when `metadata.tz` is declared; otherwise it is REJECTed per §2.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct Timestamp(i64);

impl Timestamp {
    pub fn from_epoch_ms(ms: i64) -> Self {
        Timestamp(ms)
    }
    pub fn epoch_ms(self) -> i64 {
        self.0
    }
    /// Proleptic-Gregorian year (UTC), Howard Hinnant's civil_from_days.
    pub fn year(self) -> i32 {
        let days = self.0.div_euclid(86_400_000);
        let z = days + 719_468;
        let era = (if z >= 0 { z } else { z - 146_096 }) / 146_097;
        let doe = z - era * 146_097;
        let yoe = (doe - doe / 1_460 + doe / 36_524 - doe / 146_096) / 365;
        let y = yoe + era * 400;
        let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
        let mp = (5 * doy + 2) / 153;
        let month = if mp < 10 { mp + 3 } else { mp - 9 };
        (if month <= 2 { y + 1 } else { y }) as i32
    }
}

/// §2 `channel` enum.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Channel {
    BankApi,
    EwalletCallback,
    ReconFile,
    Manual,
}

impl Channel {
    pub fn parse(raw: &str) -> Result<Self, RejectReason> {
        match raw {
            "bank_api" => Ok(Channel::BankApi),
            "ewallet_callback" => Ok(Channel::EwalletCallback),
            "recon_file" => Ok(Channel::ReconFile),
            "manual" => Ok(Channel::Manual),
            other => Err(RejectReason::ChannelUnknown { raw: other.to_string() }),
        }
    }
    pub fn canonical(self) -> &'static str {
        match self {
            Channel::BankApi => "bank_api",
            Channel::EwalletCallback => "ewallet_callback",
            Channel::ReconFile => "recon_file",
            Channel::Manual => "manual",
        }
    }
}

/// §2 `status`, canonicalised through the **ratified** alias table of CR-0007(1) (Lead, 2026-11-07):
///
/// ```text
/// COUNTERSIGNED <- countersigned, paid, settled, completed
/// PROVISIONAL   <- provisional, pending, awaiting
/// DISPUTED      <- disputed, rejected, failed
/// ```
///
/// Matching is case-insensitive. A value outside the table parses to [`Status::Unknown`] and the
/// oracle answers `Neq { StatusUnknown }` (see `equiv`) — it is **not** a parse error, which is a
/// deliberate narrowing of §2's "REJECT when value outside enum"; the ratified CR supersedes §2 here
/// and `business_rules.md` v1.1 must record the change (agent may not edit that file).
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Status {
    Countersigned,
    Provisional,
    Disputed,
    /// Value outside the ratified alias table (CR-0007(1)).
    Unknown,
}

impl Status {
    /// Ratified alias map (CR-0007(1)); never fails — unknown input maps to [`Status::Unknown`].
    pub fn from_alias(raw: &str) -> Self {
        match raw.trim().to_ascii_lowercase().as_str() {
            "countersigned" | "paid" | "settled" | "completed" => Status::Countersigned,
            "provisional" | "pending" | "awaiting" => Status::Provisional,
            "disputed" | "rejected" | "failed" => Status::Disputed,
            _ => Status::Unknown,
        }
    }

    /// Strict variant kept for callers that want the §2 REJECT behaviour.
    pub fn parse(raw: &str) -> Result<Self, RejectReason> {
        match Self::from_alias(raw) {
            Status::Unknown => Err(RejectReason::StatusUnknown { raw: raw.to_string() }),
            known => Ok(known),
        }
    }

    /// Is this value outside the ratified alias table?
    pub fn is_unknown(self) -> bool {
        matches!(self, Status::Unknown)
    }

    pub fn canonical(self) -> &'static str {
        match self {
            Status::Countersigned => "COUNTERSIGNED",
            Status::Provisional => "PROVISIONAL",
            Status::Disputed => "DISPUTED",
            Status::Unknown => "UNKNOWN",
        }
    }
}

macro_rules! patterned_string {
    ($name:ident, $pattern:literal, $field:literal) => {
        /// §2 domain field, validated against its exact pattern.
        #[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Hash)]
        pub struct $name(String);

        impl $name {
            pub fn new(raw: impl Into<String>) -> Result<Self, RejectReason> {
                let raw = raw.into();
                if !re_compiled($pattern).is_match(&raw) {
                    return Err(RejectReason::DomainFieldMalformed {
                        field: $field,
                        raw: raw.clone(),
                    });
                }
                Ok($name(raw))
            }
            pub fn as_str(&self) -> &str {
                &self.0
            }
        }
    };
}

patterned_string!(Semester, "^[0-9]{4}-[12]$", "semester");
patterned_string!(FacultyCode, "^[A-Z0-9]{3,6}$", "faculty_code");
patterned_string!(UniversityId, "^UNI-[0-9]{4}$", "university_id");
patterned_string!(MeterId, "^[A-Z0-9]{8}$", "meter_id");
patterned_string!(BillPeriod, "^[0-9]{4}-[0-9]{2}$", "bill_period");

impl BillPeriod {
    /// Calendar year encoded in `YYYY-MM`.
    pub fn year(&self) -> i32 {
        self.0[..4].parse().unwrap_or(0)
    }
}

/// §2 `utility_type` enum (E9).
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum UtilityType {
    Electricity,
    Water,
    Internet,
    Tuition,
}

impl UtilityType {
    pub fn parse(raw: &str) -> Result<Self, RejectReason> {
        match raw {
            "electricity" => Ok(UtilityType::Electricity),
            "water" => Ok(UtilityType::Water),
            "internet" => Ok(UtilityType::Internet),
            "tuition" => Ok(UtilityType::Tuition),
            other => Err(RejectReason::DomainFieldMalformed {
                field: "utility_type",
                raw: other.to_string(),
            }),
        }
    }
    pub fn canonical(self) -> &'static str {
        match self {
            UtilityType::Electricity => "electricity",
            UtilityType::Water => "water",
            UtilityType::Internet => "internet",
            UtilityType::Tuition => "tuition",
        }
    }
}

/// Business metadata that the rules treat as "insufficient" when absent (§3 M8, §5).
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Metadata {
    /// §3 M8: unit scaling is only judgeable when the unit is declared.
    pub unit: Option<String>,
    /// §2 `timestamp`: a timezone declaration, needed for zone-less timestamp strings.
    pub tz: Option<String>,
    /// §5: schema version of the business rules used to judge the pair.
    pub schema_version: Option<String>,
}

impl Metadata {
    /// Fields whose absence forces ABSTAIN / INSUFFICIENT_METADATA (§5).
    pub fn missing(&self) -> Vec<&'static str> {
        let mut missing = Vec::new();
        if self.unit.is_none() {
            missing.push("unit");
        }
        if self.tz.is_none() {
            missing.push("tz");
        }
        if self.schema_version.is_none() {
            missing.push("schema_version");
        }
        missing
    }
}


// ---------------------------------------------------------------------------------------------
// Records (§1, §2 of the task; business_rules.md §2)
// ---------------------------------------------------------------------------------------------

/// K-12 core record — the ten fields of `schema/k12_core.json`.
///
/// `None` means *absent*; §2 maps a missing mandatory field to ABSTAIN, and §6 keeps
/// `obligation_ref` optional (M3). Absence is therefore decided in `equiv`, never at parse time.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Record {
    pub idem_key: Option<IdemKey>,
    pub source_seq: Option<SourceSeq>,
    pub beneficiary_code: Option<BeneficiaryCode>,
    pub obligation_ref: Option<ObligationRef>,
    pub h_payer: Option<Commitment>,
    pub h_amount: Option<Commitment>,
    pub channel: Option<Channel>,
    pub timestamp: Option<Timestamp>,
    pub status: Option<Status>,
    pub ingestion_auth_tag: Option<Commitment>,
    pub metadata: Metadata,
}

/// The ten K-12 core property names (`schema/k12_core.json`) — the only keys a `Record` accepts,
/// besides `metadata`. P01.1b: the pair **envelope** owns `schema`, so a record carrying `schema`
/// (or any other undefined key) is rejected as `SchemaUnknown` instead of being silently ignored.
pub const K12_FIELDS: [&str; 10] = [
    "idem_key",
    "source_seq",
    "beneficiary_code",
    "obligation_ref",
    "h_payer",
    "h_amount",
    "channel",
    "timestamp",
    "status",
    "ingestion_auth_tag",
];

/// The six E9 domain property names (`schema/e9_extended.json`).
pub const E9_FIELDS: [&str; 6] = [
    "semester",
    "faculty_code",
    "university_id",
    "meter_id",
    "bill_period",
    "utility_type",
];

/// Rejects any top-level key that neither list defines (`metadata` is always allowed).
fn reject_unknown_keys(
    map: &serde_json::Map<String, serde_json::Value>,
    allowed_primary: &[&str],
    allowed_secondary: &[&str],
) -> Result<(), RejectReason> {
    for key in map.keys() {
        if key == "metadata"
            || allowed_primary.contains(&key.as_str())
            || allowed_secondary.contains(&key.as_str())
        {
            continue;
        }
        return Err(RejectReason::SchemaUnknown { field: key.clone() });
    }
    Ok(())
}

/// E9 extended record — `Record` plus the six domain fields.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct ExtendedRecord {
    pub record: Record,
    pub semester: Option<Semester>,
    pub faculty_code: Option<FacultyCode>,
    pub university_id: Option<UniversityId>,
    pub meter_id: Option<MeterId>,
    pub bill_period: Option<BillPeriod>,
    pub utility_type: Option<UtilityType>,
}

// ---------------------------------------------------------------------------------------------
// Raw (deserialization) layer — §1.2: custom deserialisers implementing the REJECT conditions
// ---------------------------------------------------------------------------------------------

#[derive(Debug, Default, Deserialize)]
pub(crate) struct RawMetadata {
    #[serde(default)]
    pub unit: Option<String>,
    #[serde(default)]
    pub tz: Option<String>,
    #[serde(default)]
    pub schema_version: Option<String>,
}

impl From<Option<RawMetadata>> for Metadata {
    fn from(raw: Option<RawMetadata>) -> Self {
        match raw {
            Some(raw) => Metadata { unit: raw.unit, tz: raw.tz, schema_version: raw.schema_version },
            None => Metadata::default(),
        }
    }
}

#[derive(Debug, Default, Deserialize)]
pub(crate) struct RawRecord {
    #[serde(default)]
    pub idem_key: Option<String>,
    #[serde(default)]
    pub source_seq: Option<serde_json::Value>,
    #[serde(default)]
    pub beneficiary_code: Option<String>,
    #[serde(default)]
    pub obligation_ref: Option<String>,
    #[serde(default)]
    pub h_payer: Option<String>,
    #[serde(default)]
    pub h_amount: Option<String>,
    #[serde(default)]
    pub channel: Option<String>,
    #[serde(default)]
    pub timestamp: Option<serde_json::Value>,
    #[serde(default)]
    pub status: Option<String>,
    #[serde(default)]
    pub ingestion_auth_tag: Option<String>,
    #[serde(default)]
    pub metadata: Option<RawMetadata>,
}

impl TryFrom<RawRecord> for Record {
    type Error = RejectReason;

    fn try_from(raw: RawRecord) -> Result<Self, Self::Error> {
        let idem_key = raw.idem_key.map(IdemKey::new).transpose()?;
        let source_seq = match raw.source_seq {
            None => None,
            Some(value) => match value.as_i64() {
                Some(int) => Some(SourceSeq::new(int)?),
                None => {
                    return Err(RejectReason::SourceSeqNotInteger { raw: value.to_string() });
                }
            },
        };
        let beneficiary_code = raw.beneficiary_code.map(BeneficiaryCode::new).transpose()?;
        let obligation_ref = raw.obligation_ref.map(ObligationRef::new).transpose()?;
        let h_payer = raw.h_payer.as_deref().map(|v| Commitment::from_hex("h_payer", v)).transpose()?;
        let h_amount = raw.h_amount.as_deref().map(|v| Commitment::from_hex("h_amount", v)).transpose()?;
        let ingestion_auth_tag = raw
            .ingestion_auth_tag
            .as_deref()
            .map(|v| Commitment::from_hex("ingestion_auth_tag", v))
            .transpose()?;
        let channel = raw.channel.as_deref().map(Channel::parse).transpose()?;
        let status = raw.status.as_deref().map(Status::from_alias);

        let metadata: Metadata = raw.metadata.into();
        let timestamp = match raw.timestamp {
            None => None,
            Some(value) => Some(parse_timestamp(&value, metadata.tz.is_some())?),
        };

        Ok(Record {
            idem_key,
            source_seq,
            beneficiary_code,
            obligation_ref,
            h_payer,
            h_amount,
            channel,
            timestamp,
            status,
            ingestion_auth_tag,
            metadata,
        })
    }
}

impl<'de> Deserialize<'de> for Record {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let map = serde_json::Map::<String, serde_json::Value>::deserialize(deserializer)?;
        reject_unknown_keys(&map, &K12_FIELDS, &[]).map_err(serde::de::Error::custom)?;
        let raw: RawRecord =
            serde_json::from_value(serde_json::Value::Object(map)).map_err(serde::de::Error::custom)?;
        raw.try_into().map_err(serde::de::Error::custom)
    }
}


/// Days since the Unix epoch for a proleptic-Gregorian date (Hinnant's `days_from_civil`).
fn days_from_civil(year: i32, month: i64, day: i64) -> i64 {
    let y = if month <= 2 { year - 1 } else { year } as i64;
    let era = (if y >= 0 { y } else { y - 399 }) / 400;
    let yoe = y - era * 400;
    let mp = if month > 2 { month - 3 } else { month + 9 };
    let doy = (153 * mp + 2) / 5 + day - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    era * 146_097 + doe - 719_468
}

/// §2 `timestamp` parsing. Accepts epoch ms (integer) or an ISO-8601 string.
///
/// * a string with an explicit offset (`Z` / `±HH:MM`) is converted to UTC epoch ms;
/// * a string **without** an offset is accepted only when `metadata.tz` is declared
///   (CR-0007: the declared zone is treated as UTC for arithmetic purposes);
/// * an ambiguous format (e.g. `"11/03"`) is REJECTed with `TimestampAmbiguous`.
fn parse_timestamp(value: &serde_json::Value, tz_declared: bool) -> Result<Timestamp, RejectReason> {
    if let Some(ms) = value.as_i64() {
        return Ok(Timestamp::from_epoch_ms(ms));
    }
    let Some(raw) = value.as_str() else {
        return Err(RejectReason::TimestampAmbiguous { raw: value.to_string() });
    };
    if raw.contains('/') {
        return Err(RejectReason::TimestampAmbiguous { raw: raw.to_string() });
    }
    let (body, offset_minutes, had_offset) = split_offset(raw);
    if !had_offset && !tz_declared {
        return Err(RejectReason::TimestampMissingTimezone { raw: raw.to_string() });
    }
    match parse_iso_body(body) {
        Some(epoch_ms) => Ok(Timestamp::from_epoch_ms(epoch_ms - offset_minutes * 60_000)),
        None => Err(RejectReason::TimestampAmbiguous { raw: raw.to_string() }),
    }
}

/// Splits a trailing `Z` / `±HH:MM` off `raw`; returns `(body, offset_minutes, had_offset)`.
fn split_offset(raw: &str) -> (&str, i64, bool) {
    if let Some(body) = raw.strip_suffix(['Z', 'z']) {
        return (body, 0, true);
    }
    if raw.len() >= 6 {
        let tail = &raw[raw.len() - 6..];
        let bytes = tail.as_bytes();
        let is_offset = (bytes[0] == b'+' || bytes[0] == b'-')
            && bytes[3] == b':'
            && tail[1..3].chars().all(|c| c.is_ascii_digit())
            && tail[4..6].chars().all(|c| c.is_ascii_digit());
        if is_offset {
            let hours: i64 = tail[1..3].parse().unwrap_or(0);
            let minutes: i64 = tail[4..6].parse().unwrap_or(0);
            let sign = if bytes[0] == b'-' { -1 } else { 1 };
            return (&raw[..raw.len() - 6], sign * (hours * 60 + minutes), true);
        }
    }
    (raw, 0, false)
}

/// Parses `YYYY-MM-DDTHH:MM[:SS[.fff]]` (UTC) into epoch milliseconds.
fn parse_iso_body(body: &str) -> Option<i64> {
    let (date, time) = body.split_once('T')?;
    let mut d = date.split('-');
    let year: i32 = d.next()?.parse().ok()?;
    let month: i64 = d.next()?.parse().ok()?;
    let day: i64 = d.next()?.parse().ok()?;
    if d.next().is_some() || !(1..=12).contains(&month) || !(1..=31).contains(&day) {
        return None;
    }
    let mut t = time.split(':');
    let hour: i64 = t.next()?.parse().ok()?;
    let minute: i64 = t.next()?.parse().ok()?;
    let second_part = t.next().unwrap_or("0");
    if t.next().is_some() {
        return None;
    }
    let (sec_str, frac_str) = match second_part.split_once('.') {
        Some((s, f)) => (s, f),
        None => (second_part, ""),
    };
    let second: i64 = sec_str.parse().ok()?;
    if !(0..=23).contains(&hour) || !(0..=59).contains(&minute) || !(0..=60).contains(&second) {
        return None;
    }
    let millis: i64 = if frac_str.is_empty() {
        0
    } else {
        let digits: String = frac_str.chars().take(3).collect();
        format!("{digits:0<3}").parse().ok()?
    };
    let days = days_from_civil(year, month, day);
    Some(days * 86_400_000 + hour * 3_600_000 + minute * 60_000 + second * 1_000 + millis)
}


#[derive(Debug, Default, Deserialize)]
pub(crate) struct RawExtendedRecord {
    #[serde(flatten)]
    pub record: RawRecord,
    #[serde(default)]
    pub semester: Option<String>,
    #[serde(default)]
    pub faculty_code: Option<String>,
    #[serde(default)]
    pub university_id: Option<String>,
    #[serde(default)]
    pub meter_id: Option<String>,
    #[serde(default)]
    pub bill_period: Option<String>,
    #[serde(default)]
    pub utility_type: Option<String>,
}

impl TryFrom<RawExtendedRecord> for ExtendedRecord {
    type Error = RejectReason;

    fn try_from(raw: RawExtendedRecord) -> Result<Self, Self::Error> {
        let record: Record = raw.record.try_into()?;
        Ok(ExtendedRecord {
            record,
            semester: raw.semester.map(Semester::new).transpose()?,
            faculty_code: raw.faculty_code.map(FacultyCode::new).transpose()?,
            university_id: raw.university_id.map(UniversityId::new).transpose()?,
            meter_id: raw.meter_id.map(MeterId::new).transpose()?,
            bill_period: raw.bill_period.map(BillPeriod::new).transpose()?,
            utility_type: raw.utility_type.as_deref().map(UtilityType::parse).transpose()?,
        })
    }
}

impl<'de> Deserialize<'de> for ExtendedRecord {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let map = serde_json::Map::<String, serde_json::Value>::deserialize(deserializer)?;
        reject_unknown_keys(&map, &K12_FIELDS, &E9_FIELDS).map_err(serde::de::Error::custom)?;
        let raw: RawExtendedRecord =
            serde_json::from_value(serde_json::Value::Object(map)).map_err(serde::de::Error::custom)?;
        raw.try_into().map_err(serde::de::Error::custom)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn idem_key_bounds() {
        assert_eq!(IdemKey::new(""), Err(RejectReason::IdemKeyEmpty));
        assert!(IdemKey::new("a".repeat(256)).is_ok());
        assert_eq!(IdemKey::new("a".repeat(257)), Err(RejectReason::IdemKeyTooLong { len: 257 }));
    }

    #[test]
    fn source_seq_must_be_positive() {
        assert_eq!(SourceSeq::new(0), Err(RejectReason::SourceSeqBelowOne { value: 0 }));
        assert_eq!(SourceSeq::new(-3), Err(RejectReason::SourceSeqBelowOne { value: -3 }));
        assert_eq!(SourceSeq::new(1).map(SourceSeq::get), Ok(1));
    }

    #[test]
    fn commitments_are_strict_hex64() {
        let ok = "0123456789abcdef".repeat(4);
        // 64 lowercase hex is the only accepted form.
        assert_eq!(Commitment::from_hex("h_payer", &ok).unwrap().to_hex(), ok);
        assert!(Commitment::from_hex("h_payer", &ok[..62]).is_err());
        assert!(Commitment::from_hex("h_payer", &ok.to_uppercase()).is_err());
        assert!(Commitment::from_hex("h_payer", &"g".repeat(64)).is_err());
        // CR-0007(7), Lead 2026-11-07: the `0x` prefix is REJECTed (strict hex64, no leniency).
        assert!(Commitment::from_hex("h_payer", &format!("0x{ok}")).is_err());
        assert!(Commitment::from_hex("h_payer", &format!("0X{ok}")).is_err());
    }

    /// CR-0007(1) ratified alias table — every alias of every group (§2) must canonicalise.
    #[test]
    fn status_alias_map_is_the_ratified_table() {
        let table: [(&str, &str); 10] = [
            ("countersigned", "COUNTERSIGNED"),
            ("paid", "COUNTERSIGNED"),
            ("settled", "COUNTERSIGNED"),
            ("completed", "COUNTERSIGNED"),
            ("provisional", "PROVISIONAL"),
            ("pending", "PROVISIONAL"),
            ("awaiting", "PROVISIONAL"),
            ("disputed", "DISPUTED"),
            ("rejected", "DISPUTED"),
            ("failed", "DISPUTED"),
        ];
        for (alias, expected) in table {
            assert_eq!(Status::from_alias(alias).canonical(), expected, "alias {alias}");
            assert_eq!(
                Status::from_alias(&alias.to_uppercase()).canonical(),
                expected,
                "alias {alias} (upper case)"
            );
            assert_eq!(
                Status::from_alias(&format!("  {alias}  ")).canonical(),
                expected,
                "alias {alias} (padded)"
            );
            assert_eq!(
                Status::parse(alias).map(Status::canonical),
                Ok(expected),
                "strict parse of {alias}"
            );
        }
        // ── group by group, one assertion each (≥ 9 required by P01.1b §2) ─────────────────────
        assert_eq!(Status::from_alias("paid"), Status::Countersigned);
        assert_eq!(Status::from_alias("settled"), Status::Countersigned);
        assert_eq!(Status::from_alias("completed"), Status::Countersigned);
        assert_eq!(Status::from_alias("pending"), Status::Provisional);
        assert_eq!(Status::from_alias("awaiting"), Status::Provisional);
        assert_eq!(Status::from_alias("rejected"), Status::Disputed);
        assert_eq!(Status::from_alias("failed"), Status::Disputed);
        assert_eq!(Status::from_alias("COUNTERSIGNED"), Status::Countersigned);
        assert_eq!(Status::from_alias("Provisional"), Status::Provisional);

        // Outside the table: parseable as Unknown (⇒ Neq StatusUnknown in `equiv`), and the strict
        // §2 helper still rejects it.
        for outside in ["MYSTERY", "settled-down", "0", ""] {
            assert!(Status::from_alias(outside).is_unknown(), "{outside:?} must be Unknown");
            assert_eq!(Status::canonical(Status::from_alias(outside)), "UNKNOWN");
            assert!(Status::parse(outside).is_err(), "{outside:?} must fail the strict parse");
        }
    }

    /// P01.1b §3: the envelope owns `schema`; a record with an undefined top-level key is rejected.
    #[test]
    fn records_reject_unknown_top_level_keys() {
        let with_schema = serde_json::json!({"idem_key": "evt-1", "schema": "k12"});
        let error = serde_json::from_value::<Record>(with_schema)
            .expect_err("a record carrying `schema` must be rejected")
            .to_string();
        assert!(error.contains("unknown top-level field \"schema\""), "{error}");

        assert!(
            serde_json::from_value::<Record>(serde_json::json!({"favourite_colour": "blue"})).is_err()
        );
        // an E9 domain key is not part of the K-12 schema
        assert!(serde_json::from_value::<Record>(serde_json::json!({"semester": "2026-1"})).is_err());
        // `metadata` remains allowed on both schemas
        assert!(serde_json::from_value::<Record>(serde_json::json!({"metadata": {"unit": "x"}})).is_ok());

        let e9 = serde_json::json!({
            "semester": "2026-1",
            "faculty_code": "FEE",
            "university_id": "UNI-0007",
            "meter_id": "MTR00A17",
            "bill_period": "2026-05",
            "utility_type": "water",
            "metadata": {"unit": "x"}
        });
        assert!(serde_json::from_value::<ExtendedRecord>(e9.clone()).is_ok());

        let mut e9_with_schema = e9;
        e9_with_schema["schema"] = serde_json::json!("e9");
        assert!(
            serde_json::from_value::<ExtendedRecord>(e9_with_schema).is_err(),
            "an E9 record carrying `schema` must also be rejected"
        );
    }

    #[test]
    fn domain_patterns() {
        assert!(Semester::new("2026-1").is_ok());
        assert!(Semester::new("2026-3").is_err());
        assert!(FacultyCode::new("FEE").is_ok());
        assert!(FacultyCode::new("fe").is_err());
        assert!(UniversityId::new("UNI-0007").is_ok());
        assert!(MeterId::new("MTR00A17").is_ok());
        assert!(BillPeriod::new("2026-05").is_ok());
        assert!(BillPeriod::new("2026-5").is_err());
    }

    #[test]
    fn timestamp_parsing() {
        let ts = parse_timestamp(&serde_json::json!("2026-05-14T09:31:07Z"), false).unwrap();
        assert_eq!(ts.year(), 2026);
        let offset = parse_timestamp(&serde_json::json!("2026-05-14T16:31:07+07:00"), false).unwrap();
        assert_eq!(offset.epoch_ms(), ts.epoch_ms());
        assert!(matches!(
            parse_timestamp(&serde_json::json!("2026-05-14T09:31:07"), false),
            Err(RejectReason::TimestampMissingTimezone { .. })
        ));
        assert!(parse_timestamp(&serde_json::json!("2026-05-14T09:31:07"), true).is_ok());
        assert!(matches!(
            parse_timestamp(&serde_json::json!("11/03"), true),
            Err(RejectReason::TimestampAmbiguous { .. })
        ));
        assert_eq!(parse_timestamp(&serde_json::json!(1_778_760_667_000i64), false).unwrap().epoch_ms(), 1_778_760_667_000);
    }

    #[test]
    fn record_deserialises_and_rejects_invalid() {
        let ok: Record = serde_json::from_value(serde_json::json!({
            "idem_key": "evt-1",
            "source_seq": 7,
            "beneficiary_code": "SSC-HN-001",
            "h_payer": "0".repeat(64),
            "h_amount": "1".repeat(64),
            "channel": "bank_api",
            "timestamp": 1_778_760_667_000i64,
            "status": "PAID",
            "ingestion_auth_tag": "2".repeat(64),
            "metadata": {"unit": "minor_units", "tz": "UTC", "schema_version": "1.0"}
        }))
        .expect("valid record");
        assert_eq!(ok.status, Some(Status::Countersigned));
        assert_eq!(ok.source_seq.map(SourceSeq::get), Some(7));
        assert!(ok.metadata.missing().is_empty());

        assert!(serde_json::from_value::<Record>(serde_json::json!({"h_amount": "xyz"})).is_err());
        assert!(serde_json::from_value::<Record>(serde_json::json!({"source_seq": "seven"})).is_err());
    }
}

