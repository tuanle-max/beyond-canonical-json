# TASK_REPORT — P01.1 — Business Object Oracle (Rust, spec-level independence)

```
Task:        P01.1 — crates/boo typed structs + equivalent() + CLI + golden/proptest
Branch:      exp/p01  (tạo từ exp/p00 HEAD = cf2c47d "docs(cr-0006)…")
Commit:      feat(boo): specification-level business object oracle (P01.1)
Input chặn:  docs/business_rules.md v1.0 (Lead-signed, agent read-only)
             sha256 = 286e82ccf59c83ec907ee92b5ed128576edacd264be5c2aa33e01bc81701225b
Contract:    AGENTS.md v1 — task này KHÔNG merge (B4: Lead review trước)
Trạng thái:  IMPLEMENTED — PASS hết test hiện có; B1 (100 pair) và CR-0007 chờ Lead
```

## 1. Tóm tắt kết quả

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Typed structs §2 | 16 field (10 K-12 + 6 E9), reject conditions ở parse | `crates/boo/src/types.rs` |
| `equivalent()` / `equivalent_extended()` | Eq / Neq / Abstain đúng §6 | `crates/boo/src/equiv.rs` |
| CLI `boo check` | output JSON + exit 0/1/2/3 | `crates/boo/src/main.rs` |
| Golden set (placeholder 5+5) | 10/10 verdict khớp, CLI cũng 10/10 | §6 dưới đây |
| proptest | reflexivity 256 case, symmetry 256 case, single-field mutation 256 case — PASS | §6 |
| Negative controls §4 (NC1–NC5) | 5/5 Neq, không collapse | §6 |
| Abstain coverage §5 | unit / tz / schema_version / missing mandatory / missing E9 domain | §6 |
| B2 dependency isolation | `cargo tree` 0 hit mutator, grep 0 hit | §7 |
| Warnings | 0 | run log §6 |
| Test suite | 16 pass, 0 fail, 1 ignored (B1 gate) | `runs/20261105T232704Z_P01.1-boo/run.log` |

## 2. Provenance của input

`docs/business_rules.md` **vẫn đang uncommitted** trong working tree (Lead-owned, agent không được
commit/không được sửa). Vì vậy task này pin input bằng sha256 ở trên; khuyến nghị Lead commit file
trước khi freeze P01 để commit của agent không trỏ vào một blob không tồn tại trong git.

## 3. Struct ↔ business_rules.md §2

| §2 field | Rust type | Canonical form | REJECT (parse error) | ABSTAIN (verdict) |
|---|---|---|---|---|
| `idem_key` | `IdemKey(String)` | string non-empty ≤256 | `IdemKeyEmpty`, `IdemKeyTooLong` | missing |
| `source_seq` | `SourceSeq(u64)` | int ≥ 1 | `SourceSeqNotInteger`, `SourceSeqBelowOne` | missing |
| `beneficiary_code` | `BeneficiaryCode(String)` | string non-empty | `BeneficiaryCodeEmpty` | missing |
| `obligation_ref` | `ObligationRef(String)` | string non-empty | `ObligationRefEmpty` | optional (M3) |
| `h_payer` | `Commitment([u8;32])` | hex64 lowercase | `CommitmentMalformed` | missing |
| `h_amount` | `Commitment([u8;32])` | hex64 lowercase | `CommitmentMalformed` | missing |
| `channel` | `enum Channel` | `bank_api\|ewallet_callback\|recon_file\|manual` | `ChannelUnknown` | missing |
| `timestamp` | `Timestamp(i64)` | UTC epoch ms | `TimestampMissingTimezone`, `TimestampAmbiguous` | missing |
| `status` | `enum Status` | `COUNTERSIGNED\|PROVISIONAL\|DISPUTED` | `StatusUnknown` | missing |
| `ingestion_auth_tag` | `Commitment([u8;32])` | hex64 lowercase | `CommitmentMalformed` | missing |
| `semester` | `Semester` | `^[0-9]{4}-[12]$` | `DomainFieldMalformed` | missing on e9 |
| `faculty_code` | `FacultyCode` | `^[A-Z0-9]{3,6}$` | `DomainFieldMalformed` | missing on e9 |
| `university_id` | `UniversityId` | `^UNI-[0-9]{4}$` | `DomainFieldMalformed` | missing on e9 |
| `meter_id` | `MeterId` | `^[A-Z0-9]{8}$` | `DomainFieldMalformed` | missing on e9 |
| `bill_period` | `BillPeriod` | `^[0-9]{4}-[0-9]{2}$` | `DomainFieldMalformed` | missing on e9 |
| `utility_type` | `enum UtilityType` | `electricity\|water\|internet\|tuition` | `DomainFieldMalformed` | missing on e9 |

Ghi chú thiết kế: field **thiếu** không phải parse error. §2 xếp "missing" vào cột ABSTAIN, nên
`Record` giữ `Option<…>` và `equiv` mới quyết định Eq/Neq/Abstain. Parse chỉ reject giá trị **có mặt
nhưng sai** — đúng §1.2 ("custom deserializers thực hiện REJECT conditions").

## 4. Verdict ↔ §3 / §5 / §6

Thứ tự đánh giá (cố định, có thể audit một lần đọc):

1. §5 metadata thiếu (`unit`, `tz`, `schema_version`) → `Abstain`, reason `INSUFFICIENT_METADATA: …`
   (danh sách được sort để verdict đối xứng tuyệt đối).
2. Field bắt buộc **vắng** ở một trong hai bên → `Abstain` (§2 cột ABSTAIN).
3. Field bắt buộc **khác canonical** → `Neq { Field }` (§6).
4. `obligation_ref` (optional): cùng vắng → OK; cùng có và bằng → OK; còn lại → `Neq` (§6).
5. E9: 6 domain field so sánh như (2)/(3).
6. §3 M7 + `bill_period`: năm phải ∈ `[timestamp.year − 1, timestamp.year]`, vi phạm → `Neq { CrossField "M7+bill_period" }`.
7. Không vi phạm gì → `Eq`.

§3 M8 được thực thi ở dạng điều kiện tiên quyết (`unit` phải khai báo, nếu không → Abstain); spec
không định nghĩa phép quy đổi nào → xem CR-0007 (6).

§3 source_seq đơn điệu: spec ghi rõ "REJECT ở tầng mutator, không phải BOO" → BOO **không** kiểm tra.
Đây là chủ ý của spec, không phải thiếu sót.

## 5. Lỗi thật phát hiện trong quá trình validate (không phải workaround)

Test tự viết đã bắt được 3 defect thật của agent + 1 điểm lỏng của test. Ghi lại để Lead audit chất
lượng validation (R2, R8):

| # | Triệu chứng | Nguyên nhân | Sửa |
|---|---|---|---|
| D1 | `Timestamp::year()` trả 58336 cho 2026 | chia ms cho `86_400` (giây/ngày) thay vì `86_400_000` (ms/ngày) | `div_euclid(86_400_000)` |
| D2 | `if z >= 0 { z } else { z - 146_096 } / 146_097` — nhánh else "nuốt" phép chia | quy tắc parse Rust: block sau `else` là expression nên `/ 146_097` gắn vào else-block | thêm ngoặc: `(if … { … } else { … }) / 146_097` (2 chỗ) |
| D3 | proptest panic "attempt to subtract with overflow" | `left.epoch_ms() - right.epoch_ms()` tràn i64 khi timestamp = `i64::MAX` | `saturating_sub(..).unsigned_abs()` |
| D4 | `{"semester": "2026-3"}` được `Record` chấp nhận | khi parse bằng `Record`, field E9 là unknown field nên serde bỏ qua | test tách đúng schema (E9 field phải parse bằng `ExtendedRecord`); hành vi lib là đúng vì k12 không có field đó |

Không defect nào bị che bằng cách nới rule; D1–D3 là bug thuần tuý của implementation.

## 6. Kết quả test (nguyên văn từ run log)

Run log: `runs/20261105T232704Z_P01.1-boo/run.log` (sha256 `19e869ac…d733cb`).

### 6.1 Golden set + CLI

```
E01 expect=Eq  got=Eq  exit=0 reason=-   labels=['identical']
E02 expect=Eq  got=Eq  exit=0 reason=-   labels=['§2 status alias map: PAID -> COUNTERSIGNED']
E03 expect=Eq  got=Eq  exit=0 reason=-   labels=['§2 timestamp: epoch ms vs RFC 3339 Z instant']
E04 expect=Eq  got=Eq  exit=0 reason=-   labels=['§6 optional field: obligation_ref absent (M3)']
E05 expect=Eq  got=Eq  exit=0 reason=-   labels=['§4 NC5 tolerance: timestamps 1000 ms apart']
N01 expect=Neq got=Neq exit=1 reason=FIELD_MISMATCH: beneficiary_code  labels=['NC3 (§4)']
N02 expect=Neq got=Neq exit=1 reason=FIELD_MISMATCH: h_amount          labels=['NC1 (§4)']
N03 expect=Neq got=Neq exit=1 reason=FIELD_MISMATCH: status            labels=['NC4 (§4)']
N04 expect=Neq got=Neq exit=1 reason=FIELD_MISMATCH: timestamp         labels=['NC5 (§4)']
N05 expect=Neq got=Neq exit=1 reason=FIELD_MISMATCH: h_payer           labels=['NC2 (§4)']
CLI golden-set agreement: 10/10
ABSTAIN-DEMO      stdout={"reason":"INSUFFICIENT_METADATA: unit","verdict":"Abstain"} exit=2
PARSE-ERROR-DEMO  stdout={"reason":"h_amount: not 64 lowercase hex (000…) at line 1 column 85","verdict":"ParseError"} exit=3
```

`golden_set: version=0.1.0 status=placeholder rules=docs/business_rules.md v1.0 pairs=10 eq=5
negative=5 verdicts={"Eq": 5, "Neq": 5}`

### 6.2 Toàn bộ suite (16 test)

```
lib        7 passed  (idem_key_bounds, source_seq_must_be_positive, commitments_are_strict_hex64,
                      status_alias_map, domain_patterns, timestamp_parsing,
                      record_deserialises_and_rejects_invalid)
golden_set 1 passed, 1 ignored  (golden_set_is_complete = B1 gate)
proptests  8 passed  (reflexivity, symmetry, single_field_mutation_is_never_eq,
                      negative_controls_never_collapse, abstain_conditions_are_covered,
                      m7_bill_period_is_enforced, invalid_records_are_rejected_by_the_parser,
                      cli_exit_codes_follow_the_contract)
warnings: none
```

### 6.3 Mapping §4.2 → test

| Yêu cầu §4.2 | Test |
|---|---|
| Reflexivity | `reflexivity_holds_for_complete_records` (256 case, `prop_assume` metadata đủ theo §5) |
| Symmetry | `symmetry_holds` (256 case; so cả verdict đầy đủ, không chỉ class) |
| Negative controls §4 | `negative_controls_never_collapse` (NC1–NC5, kiểm cả đối xứng) |
| Parse reject → exit 3, không Eq | `invalid_records_are_rejected_by_the_parser` + `cli_exit_codes_follow_the_contract` |


## 7. B2 — Dependency isolation (bằng chứng)

```
$ cargo tree --depth 1
boo v0.1.0 (/repo/crates/boo)
├── regex v1.13.1
├── serde v1.0.229
└── serde_json v1.0.154
[dev-dependencies]
└── proptest v1.12.0

$ cargo tree | grep -E 'rfc8785|cyberphone|canonicaliz|jcs'
(no output, exit 1)

$ grep -rn 'json.dumps\|JSON.stringify' src tests
(no output, exit 1)
```

BOO **không** chia sẻ dependency với mutator (rfc8785 / cyberphone-json-canonicalization /
jsoncanonicalizer). Đây là điều kiện để oracle có giá trị độc lập (bằng chứng P1).

## 8. Diễn giải chờ Lead — CR-0007

S1 buộc phải mở CR thay vì tự suy diễn. Sáu điểm đã ghi `docs/CHANGE_REQUEST.md` (CR-0007) và đánh
dấu `CR-0007` ngay trong code:

| # | Điểm mơ hồ | Diễn giải đang chạy | Nếu Lead chốt khác thì ảnh hưởng |
|---|---|---|---|
| 1 | Alias map `status` ("v.v.") | 3 tên canonical không phân biệt hoa/thường + `paid` → COUNTERSIGNED | `Status::parse` |
| 2 | Mandatory vs optional | 9 mandatory + `obligation_ref` optional + 6 E9 bắt buộc khi schema=e9 | `compare_core` / `equivalent_extended` |
| 3 | Vị trí metadata (unit/tz/schema_version) | object `metadata` trong từng record | schema pair file + CLI |
| 4 | Dung sai timestamp | `TIMESTAMP_TOLERANCE_MS = 1000` | ảnh hưởng trực tiếp UCR |
| 5 | Reason code khi thiếu field bắt buộc | `INSUFFICIENT_METADATA: <field>` | vocabulary `AbstainReason` |
| 6 | M8 "unit scaling" không có phép tính | không quy đổi; `unit` chỉ là điều kiện tiên quyết | nếu cần quy đổi phải có công thức |

## 9. Acceptance

| Mã | Nội dung | Trạng thái |
|---|---|---|
| B1 | Golden set 100/100 (50 Eq + 50 Neq/Abstain) | **PENDING** — agent mới có 5+5 placeholder; test `golden_set_is_complete` đã viết và `#[ignore]`, chạy `cargo test -- --ignored` sau khi Lead điền |
| B2 | Không dependency chung với mutator | **PASS** (§7) |
| B3 | Mọi Abstain condition của §5 có ≥1 test | **PASS** — `abstain_conditions_are_covered`: unit / tz / schema_version / missing mandatory / missing E9 domain |
| B4 | Lead review trước merge | **PENDING** — KHÔNG merge; commit nằm trên `exp/p01` |
| B5 | 5 NC đều Neq, không Eq | **PASS** (§6.1, §6.3) |

> **Handoff note (P05.2)** — the approved LaTeX subsection for the divergence finding is staged in
> `docs/P05_2_SNIPPET_divergence.tex` (verbatim from the Lead's 2026-11-07 decision): it is **not**
> built and **not** `\input`-ed by `tex/manuscript.tex`; the Lead inserts it manually at P05.2.
> Full handoff record in §12.

## 10. Artefact & hash

```
crates/boo/Cargo.toml, Cargo.lock            (lock = pin độ phân giải Rust)
crates/boo/src/{lib,types,equiv,main}.rs
crates/boo/tests/{golden_set.json,golden_set.rs,proptests.rs}

target/release/libboo.rlib  sha256 c95ad04a15edc2321a5da905171b7c1d1b7bdcb9315db5481cd4ecb44d999693
target/release/boo          sha256 d4cb04ebf7bdf86e942a975fb42bbffac6053687a6b65423ff22d4f7e5aa0da5
runs/20261105T232704Z_P01.1-boo/run.log
                            sha256 19e869ac994d990ee5b6fbd927ae744004d1729c68fa0b07956b674b89d733cb
```

Môi trường build: **Linux container p005** (Ubuntu 24.04, rustc/cargo 1.99.1 cài qua rustup).
Lý do: host Windows không có `link.exe` (MSVC Build Tools vắng mặt) nên không build script/proc-macro
Rust nào link được — `cargo build` fail "linker `link.exe` not found". Cùng loại ràng buộc môi
trường đã gặp ở P00.5 (Device Guard chặn Go) → Linux là đường build được phép.

## 11. Việc mở / cần Lead

1. **B1**: cấp 100 pair vào `crates/boo/tests/golden_set.json` (đặt `status: "final"`), agent chạy lại.
2. **CR-0007** (6 điểm §8): chốt, hoặc cấp business_rules v1.1. Điểm (4) — dung sai 1 giây — ảnh
   hưởng trực tiếp UCR nên cần chốt trước P01.3.
3. **R7 / pins**: crate `boo` cần `serde`, `serde_json`, `regex`, `proptest`. Các dependency này
   **chưa nằm trong `pins/`** vì `pins/*` thuộc danh sách CẤM của task này. Hiện pin bằng
   `crates/boo/Cargo.lock` (committed, exact versions). Cần Lead cấp phép thêm block Rust vào
   `pins/DIGESTS.json` nếu muốn đúng R7 theo nghĩa chặt — agent không tự làm.
4. **B4**: review `types.rs` (parse rules) và `equiv.rs` (thứ tự đánh giá) trước merge.
5. `docs/business_rules.md` vẫn uncommitted — nên commit trước khi freeze để provenance đóng kín.
6. Task này độc lập với P00.6: P01.3 vẫn chờ **cả** P00.6 (CR-0006) và P01.1 (B1 + CR-0007).


## 12. Handoff — P05.2 divergence snippet (Lead Decision 2, APPROVED 2026-11-07)

Lead decision 2026-11-07 §III: *"APPROVED. Agent lưu nguyên văn snippet vào
`docs/P05_2_SNIPPET_divergence.tex`"*. Trạng thái: **STAGED, chưa chèn vào manuscript**.

| Hạng mục | Nội dung |
|---|---|
| File | `docs/P05_2_SNIPPET_divergence.tex` (53 dòng) |
| sha256 | `06d6efe291919a8061b3921861b03cf0ef3c3e60384ab48dea072d3708fe77a5` |
| Nội dung | Nguyên văn khối LaTeX của Lead (subsection "Spec vs.\ Implementation Divergence: DR-TEA Case Study"), không sửa một chữ trong prose |
| Provenance | Lead decision 2026-11-07 ("CR-0006 — divergence là finding"), ghi trong comment đầu file |

Ràng buộc của Lead — đã kiểm:

| Ràng buộc | Trạng thái |
|---|---|
| Không thuộc `tex/*` | **OK** — file nằm ở `docs/`, `tex/*` không bị chạm (`git diff p00-close -- tex/` rỗng) |
| Không build trong `make build-tex` | **OK** — `docs/` ngoài phạm vi build; không có `\input{}` nào trỏ tới file này (grep = 0 hit) |
| Ghi rõ handoff trong report | **OK** — mục này + callout ở §9 |
| sha256 ghi vào `docs/FREEZE.md` tại P05 freeze | **PENDING @P05** — `docs/FREEZE.md` đang frozen, agent không sửa; Lead ghi khi P05 freeze |

Hai quan sát lúc transcribe (agent ghi lại, **không** tự sửa text của Lead):

1. Trong prose có ký tự Unicode `↔` ("spec↔implementation"). Với llncs + pdflatex cần
   `\usepackage[utf8]{inputenc}` hoặc thay bằng `$\leftrightarrow$`. Giữ nguyên như Lead cấp.
2. `\ref{eq:rootchain}` phải resolve trong manuscript đích — cần xác nhận tên label của phương
   trình root-chaining tại thời điểm chèn (nếu label khác, sửa `\ref`).

Việc của Lead tại P05.2: chèn snippet vào `tex/manuscript.tex` (sau RQ1 results), cập nhật
`docs/FREEZE.md` với sha256 ở trên, và (nếu cần) xử lý hai quan sát ở trên.

