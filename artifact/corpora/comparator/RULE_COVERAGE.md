# R2C-R1 normative rule coverage (corrected)

| Contract rule | Implemented by | Stage | Fix |
|---|---|---|---|
| Exact integer/decimal JSON tokens (no binary float) | strict parse with parse_float token capture, parse_int int | A | F-R2C-01 |
| Monetary lexical bounds (24 len, 16 int digits, 6 frac) | procedural full-string match | C | F-R2C-01/04 |
| Negative zero / sign / exponent rejection | procedural token scan | C | F-R2C-01 |
| Alias validated independently then compared after normalization | `_alias` with per-alias validator | C | F-R2C-02 |
| NFC-equivalent beneficiary aliases are not a conflict | NFC applied per alias before compare | C | F-R2C-02 |
| Timestamp TZ optional -> ABSTAIN TIMESTAMP_MISSING_TZ | regex TZ optional + abstain branch | C | F-R2C-03 |
| Bad calendar/clock/offset -> TIMESTAMP_MALFORMED | procedural | C | F-R2C-03 |
| Empty commitment root normative | `_mth([])` = SHA256(0x02 0x00) | E | F-R2C-05 |
| Nonempty tree construction unchanged | same `_k`/`_node`/`_mth` | E | - |
| Closed schema / UNKNOWN_FIELD | JSON Schema Draft 2020-12, additionalProperties=false | B | F-R2C-06 |
| Precedence: specific reason beats schema generic type error | CATEGORY rank ordering | C | F-R2C-06 |
| Duplicate keys, malformed JSON | object_pairs_hook / parse_constant | A | - |
| Currency closure, scale registry, event_id, obligation_ref | procedural | C | - |
| Admission precedence + reason ranks | `_precedence` | C | - |
| JCS serialization | rfc8785 0.1.3 (shared standards library, disclosed) | D | - |

JSON Schema expresses only closed-schema and gross type constraints; semantic transforms, cross-field alias
validation, precedence and reason mapping are procedural. `required` is intentionally not used in the schema so
missing-field cases map to contract ABSTAIN reasons.
