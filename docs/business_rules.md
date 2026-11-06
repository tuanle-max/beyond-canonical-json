# business_rules.md
# AUTHOR: Lead — AGENT MUST NOT EDIT (except for this v1.1 update as directed)
# VERSION: 1.1 · DATE: 2026-11-08 · STATUS: signed

## 1. Scope
Áp dụng cho schema k12_core (9 required fields) và e9_extended (15 required fields).
BOO Rust (P01.1) implement ĐÚNG các rule dưới đây.
Mọi thay đổi rule → tăng VERSION → đổi pid (manifest input).

## 2. Per-field rules (v1.1)

| Field         | Canonical form        | REJECT when                    | ABSTAIN when                     |
|---------------|-----------------------|--------------------------------|----------------------------------|
| idem_key      | string, non-empty     | empty or >256 chars            | missing                          |
| source_seq    | int ≥ 1               | negative, non-integer          | missing                          |
| beneficiary_code | string             | k12: không khớp `^[A-Z0-9-]{3,16}$`<br>e9: free-text Unicode, empty | missing |
| obligation_ref | string or null       | type khác string/null          | missing → treat as absent (M3)   |
| h_payer       | hex64 lowercase       | length != 64, non-hex, hoặc có `0x` prefix | missing |
| h_amount      | hex64 lowercase       | length != 64, non-hex, hoặc có `0x` prefix | missing |
| channel       | enum {bank_api, ewallet_callback, recon_file, manual} | value outside enum | missing |
| timestamp     | ISO-8601 UTC với 3 chữ số ms thực tế (vd `2026-11-08T07:00:00.123Z`) | không khớp pattern `^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z$` | missing hoặc format mơ hồ |
| status        | enum {COUNTERSIGNED, PROVISIONAL, DISPUTED} via alias map | unknown value | missing |
| ingestion_auth_tag | hex64 lowercase  | length != 64                   | missing                          |
| semester      | regex ^[0-9]{4}-[12]$ | not matching                   | missing on e9                    |
| faculty_code  | regex ^[A-Z0-9]{3,6}$ | not matching                   | missing on e9                    |
| university_id | regex ^UNI-[0-9]{4}$  | not matching                   | missing on e9                    |
| meter_id      | regex ^[A-Z0-9]{8}$   | not matching                   | missing on e9                    |
| bill_period   | regex ^[0-9]{4}-[0-9]{2}$ | not matching             | missing on e9                    |
| utility_type  | enum {electricity, water, internet, tuition} | outside enum | missing on e9 |

**Alias map ratified (case-insensitive, sau trim + ASCII lowercase):**
- COUNTERSIGNED ← {countersigned, paid, settled, completed}
- PROVISIONAL ← {provisional, pending, awaiting}
- DISPUTED ← {disputed, rejected, failed}
- Giá trị ngoài bảng → Neq StatusUnknown

**Metadata object (optional):**
- Chứa tối đa 3 keys: `unit` ∈ {vnd, thousand_vnd, million_vnd}, `tz` ∈ {UTC, Asia/Ho_Chi_Minh, Asia/Singapore}, `schema_version` ∈ {k12_core, e9_extended}.
- Thiếu bất kỳ key nào trong 3 key trên → Abstain `INSUFFICIENT_METADATA: <key>`.

**Amount canonicalisation (M8):**
- Input: chuỗi decimal scale ≤ 2 hoặc chuỗi nguyên.
- Fraction khác `.00` → Reject `AmountFractional`.
- Float → Reject `AmountMalformed`.
- major → minor bằng số học decimal chính xác (×100).
- unit khác nhau giữa 2 record → Neq `UnitMismatch`.

## 3. Cross-field rules
- M7 (timestamp) + bill_period: năm bill_period phải ∈ [timestamp.year − 1, timestamp.year]; ngoài khoảng → REJECT.
- source_seq phải tăng đơn điệu trong cùng beneficiary_code + obligation_ref; nếu đảo lộn → REJECT ở tầng mutator, không phải BOO.

## 4. Negative controls (must NOT collapse under P1)
Cặp (d, d') sau PHẢI cho verdict Neq:
- NC1: amount khác nhau (minor_units)
- NC2: payer commitment input khác (payer_id hoặc salt)
- NC3: beneficiary_code khác
- NC4: status khác
- NC5: timestamp khác > 1000 ms (TIMESTAMP_TOLERANCE_MS = 1000)

## 5. Abstention policy
Khi thiếu metadata nghiệp vụ để phán đoán, BOO trả về Abstain với reason_code "INSUFFICIENT_METADATA:<field>". KHÔNG đoán.

## 6. Equivalence definition (cho BOO equivalent(a,b))
Eq nếu và chỉ nếu: mọi field mandatory có giá trị canonical bằng nhau; mọi field optional cả hai cùng absent HOẶC cùng present với giá trị canonical bằng nhau; KHÔNG có cross-field rule nào bị vi phạm.
Neq nếu có ít nhất 1 field mandatory khác canonical form HOẶC cross-field rule bị vi phạm.

## 7. Layering T_S / BOO
- T_S = ingestion gate (reject với reason code cụ thể).
- BOO = oracle độc lập (Neq/Abstain với reason code). Record đưa thẳng vào BOO (bypass T_S) vẫn phải trả verdict đúng (vd status lạ → Neq StatusUnknown).
