//! canon-drift **Business Object Oracle** (P01.1).
//!
//! A specification-level oracle for `docs/business_rules.md` v1.0: typed business objects (§2),
//! an abstention-aware equivalence verdict (§3/§5/§6) and a CLI (`boo check`).
//!
//! The crate is intentionally **independent of the mutator stack** (no `rfc8785`, no
//! `cyberphone/json-canonicalization`, no `jsoncanonicalizer`): the oracle judges the rules, it does
//! not reuse the code it is supposed to audit (P01.1 acceptance B2).

pub mod equiv;
pub mod types;

pub use equiv::{
    equivalent, equivalent_extended, AbstainReason, NeqReason, Verdict, TIMESTAMP_TOLERANCE_MS,
};
pub use types::{
    BeneficiaryCode, BillPeriod, Channel, Commitment, ExtendedRecord, FacultyCode, IdemKey, Metadata,
    MeterId, ObligationRef, Record, RejectReason, Semester, SourceSeq, Status, Timestamp,
    UniversityId, UtilityType, HEX64_LEN, MAX_IDEM_KEY_LEN,
};
