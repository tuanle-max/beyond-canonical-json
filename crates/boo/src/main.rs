//! `boo check` — command-line front end of the Business Object Oracle (P01.1 §3.1).
//!
//! Usage:
//!
//! ```text
//! boo check --schema k12|e9 --pair <path.json>
//! ```
//!
//! The pair file holds `{"a": {...}, "b": {...}}`. Output is a single JSON line
//! `{"verdict": "Eq"|"Neq"|"Abstain", "reason": "..."}`.
//!
//! Exit codes: `0` Eq · `1` Neq · `2` Abstain · `3` parse / usage error.

use std::process::ExitCode;

use boo::{equivalent, equivalent_extended, ExtendedRecord, Record, Verdict};
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct PairFile<T> {
    a: T,
    b: T,
}

fn usage() -> ExitCode {
    eprintln!("usage: boo check --schema k12|e9 --pair <path.json>");
    ExitCode::from(3)
}

fn emit(verdict: &Verdict) -> ExitCode {
    let payload = serde_json::json!({
        "verdict": verdict.code(),
        "reason": verdict.reason_text(),
    });
    println!("{payload}");
    match verdict {
        Verdict::Eq => ExitCode::from(0),
        Verdict::Neq { .. } => ExitCode::from(1),
        Verdict::Abstain { .. } => ExitCode::from(2),
    }
}

fn parse_error(message: impl std::fmt::Display) -> ExitCode {
    let payload = serde_json::json!({
        "verdict": "ParseError",
        "reason": message.to_string(),
    });
    println!("{payload}");
    eprintln!("boo: {message}");
    ExitCode::from(3)
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.first().map(String::as_str) != Some("check") {
        return usage();
    }

    let mut schema: Option<String> = None;
    let mut pair_path: Option<String> = None;
    let mut index = 1;
    while index < args.len() {
        match args[index].as_str() {
            "--schema" => {
                schema = args.get(index + 1).cloned();
                index += 2;
            }
            "--pair" => {
                pair_path = args.get(index + 1).cloned();
                index += 2;
            }
            _ => return usage(),
        }
    }
    let (Some(schema), Some(pair_path)) = (schema, pair_path) else {
        return usage();
    };

    let raw = match std::fs::read_to_string(&pair_path) {
        Ok(raw) => raw,
        Err(error) => return parse_error(format!("cannot read {pair_path}: {error}")),
    };

    match schema.as_str() {
        "k12" => match serde_json::from_str::<PairFile<Record>>(&raw) {
            Ok(pair) => emit(&equivalent(&pair.a, &pair.b)),
            Err(error) => parse_error(error),
        },
        "e9" => match serde_json::from_str::<PairFile<ExtendedRecord>>(&raw) {
            Ok(pair) => emit(&equivalent_extended(&pair.a, &pair.b)),
            Err(error) => parse_error(error),
        },
        other => parse_error(format!("unknown schema {other:?} (expected k12 or e9)")),
    }
}
