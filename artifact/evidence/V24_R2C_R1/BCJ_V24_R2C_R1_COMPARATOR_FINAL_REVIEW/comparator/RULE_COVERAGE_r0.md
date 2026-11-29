# R2C rule coverage: JSON Schema vs procedural normalization

| Contract rule | Implemented by | Stage |
|---|---|---|
| Closed schema / UNKNOWN_FIELD | JSON Schema `additionalProperties: false` (Draft 2020-12, jsonschema 4.26.0) | B |
| Object/field JSON types | JSON Schema `type` keywords (gross type gate) | B |
| Duplicate-key rejection | procedural strict parse with object_pairs_hook | A |
| JSON malformed / NaN / Inf / trailing tokens | procedural strict parse (`parse_constant`, json errors) | A |
| Unicode validity (C0/C1, surrogate), NFC | procedural (`_nfc_ok`, unicodedata NFC) | C |
| event_id grammar | procedural regex `^[A-Za-z0-9_-]{1,256}$` | C |
| Currency closure + registry | procedural (`_norm_currency`, REGISTRY) | C |
| Scale integer-token + registry equality | procedural (`_norm_scale`) | C |
| Timestamp grammar/offset/epoch-ms/fraction | procedural (`_norm_timestamp`, exact integer arithmetic) | C |
| Timestamp missing tz -> ABSTAIN | procedural | C |
| Monetary grammar, Decimal ROUND_HALF_UP, overflow | procedural (`_norm_amount`, Decimal prec 60) | C |
| Alias resolution + every supplied alias validated + conflict | procedural (`_alias`) | C |
| optional null == absent (obligation_ref) | procedural (`_norm_ref`) | C |
| Admission precedence + reason ranks | procedural (`_precedence`, CATEGORY) | C |
| JCS serialization | rfc8785 0.1.3 (shared standards library, disclosed) | D |

JSON Schema is used where it expresses the constraint without changing the normative reason taxonomy;
semantic transforms and cross-field validation are procedural. Schema `required` is deliberately NOT used so
that missing-field cases map to the contract ABSTAIN reasons rather than to generic schema errors.
