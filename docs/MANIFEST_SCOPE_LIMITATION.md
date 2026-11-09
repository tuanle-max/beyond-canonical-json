# MANIFEST_SCOPE_LIMITATION — minimal viable semantic profile vs. full `T_S`

**Status:** scope note for the evaluated subset. This document does not change any artifact; it
records precisely what the semantic profile `M_sem` promises versus what the simulator's typed
transform `T_S` actually does.

## 1. Current `M_sem` rules (normative commitment profile)

`M_sem` is defined in `scripts/g2_actual_pipeline.py` as:

```json
{"schema": "drtea-payment", "version": "1.0",
 "rules": ["timestamp-iso8601-utc-required",
           "amount-decimal-2-round-half-up",
           "unicode-nfc"]}
```

Its JCS-canonical SHA-256 is `pid_sem_32 = d7deab47…` (audited at Gate F9-A). The three rules state:

| # | rule | promise |
|---|------|---------|
| 1 | `timestamp-iso8601-utc-required` | instants are ISO-8601 in UTC |
| 2 | `amount-decimal-2-round-half-up` | monetary amounts are decimal, scale 2, half-up rounding |
| 3 | `unicode-nfc` | text identifiers are Unicode NFC |

## 2. Rules handled by `T_S` but **not** named in `M_sem`

The simulator's typed transform (`scripts/jcommon.py`: `beta`, `typed`, `currency_of`,
`beneficiary_of`, `parse_minor`; and the canonical normalizer `py/canon/transform.py`) applies a
larger rule set than the three rules above. These behaviours are part of the evaluated pipeline but
are **not** declared in the normative `M_sem`:

- **Null vs. absent field handling.** `beta()`/`typed()` treat a `null` `obligation_ref` and an
  *absent* `obligation_ref` as equivalent (the case family `Null/Defaults` in J01).
- **Schema alias resolution.** `currency_of()` accepts both `currency` and the alias `cur`;
  `beneficiary_of()` accepts `beneficiary_code` and `beneficiary` (family `Schema Aliases`).
- **Precision limits for monetary values.** `parse_minor()` resolves `value * 10**scale`; the canonical
  `canonical_amount_minor_units()` enforces `scale ∈ [0, 6]` and rejects fractional minor units.
- **Invalid-input rejection semantics.** `beta()` fails closed (returns `None`) when a mandatory field
  is missing; `canonical_amount_minor_units()` rejects booleans, floats, negatives and malformed
  amounts (`AmountMalformed`, `AmountFractional`). Fail-closed → no commitment is produced.
- **Currency-scale validation.** an amount is only defined when a non-null `scale` and a recognised
  `currency`/`cur` are present; otherwise the case is classed `Ambiguous` and fail-closed
  (`j01_summary.json`: `ambiguous_fail_closed = 30`, `ambiguous_accepted = 0`).

None of the above has a dedicated rule string in `M_sem`; they are implicit in the reference
implementation `T_S`, not in the published profile.

## 3. Why this is a "minimal viable profile" for the evaluated subset

For the J01 equivalent/non-equivalent/ambiguous cohorts and the G2 replay, the three `M_sem` rules
cover the *byte-determining* normalisations that distinguish the evaluated cases: instant formatting,
decimal money, and Unicode composition. The remaining `T_S` behaviours (null/absent, aliasing,
precision caps, rejection) matter for correctness but were exercised as **case families** rather than
frozen as profile clauses. The profile is therefore "minimal viable": sufficient to reproduce the
evaluated subset deterministically, **not** a complete normative contract for arbitrary input.

Consequence: an independent implementer who reads only `M_sem` would not, on its own, reproduce the
`Null/Defaults`, `Schema Aliases`, precision-cap or rejection behaviour of `T_S`. Those remain
implementation-defined for now.

## 4. Roadmap — normative contract extension (future work)

To close the gap between `M_sem` and `T_S`, a future profile revision should add:

1. **JSON Schema reference hash** — pin `schema/k12_core.json` (+ E9 extension) by content hash so the
   field vocabulary and types are part of the contract.
2. **Normative algorithm references** — cite ISO 8601 (timestamps), RFC 8785 (JCS canonicalisation),
   and UAX #15 (Unicode normalisation, NFC) explicitly, rather than by paraphrased rule name.
3. **Test-vector hashes** — include the golden/KAT digests as part of the manifest so conformance is
   checkable against a fixed vector set (cf. `vectors/golden_v1.json`, the F9-A KATs).
4. **Explicit null/default/alias rules** — promote the `Null/Defaults` and `Schema Aliases` behaviours
   from implicit `T_S` semantics into named, versioned profile clauses, with their own conformance
   vectors.

Until these are added, `M_sem` should be read as a minimal, version-pinned profile for the evaluated
subset, and any reuse outside that subset must consult `T_S` (`jcommon.py` / `py/canon/transform.py`)
directly.
