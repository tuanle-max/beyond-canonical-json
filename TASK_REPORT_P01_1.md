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
| Golden set B1 (100 pairs, seed 42) | **100/100 verdict + reason khớp** | §13 |
| proptest | reflexivity 256 case, symmetry 256 case, single-field mutation 256 case — PASS | §6 |
| Negative controls §4 (NC1–NC5) | 5/5 Neq, không collapse | §6 |
| Abstain coverage §5 | unit / tz / schema_version / missing mandatory / missing E9 domain | §6 |
| B2 dependency isolation | `cargo tree` 0 hit mutator, grep 0 hit | §7 |
| Warnings | 0 | run log §6 |
| Test suite | 17 pass, 0 fail (7 lib + 2 golden-set + 8 proptests) | `runs/20261105T235057Z_P01.1-golden-set/run.log` |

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

Test tự viết đã bắt được 4 defect thật của agent + 1 điểm lỏng của test (D5 lộ ra ở bước B1). Ghi
lại để Lead audit chất lượng validation (R2, R8):

| # | Triệu chứng | Nguyên nhân | Sửa |
|---|---|---|---|
| D1 | `Timestamp::year()` trả 58336 cho 2026 | chia ms cho `86_400` (giây/ngày) thay vì `86_400_000` (ms/ngày) | `div_euclid(86_400_000)` |
| D2 | `if z >= 0 { z } else { z - 146_096 } / 146_097` — nhánh else "nuốt" phép chia | quy tắc parse Rust: block sau `else` là expression nên `/ 146_097` gắn vào else-block | thêm ngoặc: `(if … { … } else { … }) / 146_097` (2 chỗ) |
| D3 | proptest panic "attempt to subtract with overflow" | `left.epoch_ms() - right.epoch_ms()` tràn i64 khi timestamp = `i64::MAX` | `saturating_sub(..).unsigned_abs()` |
| D4 | `{"semester": "2026-3"}` được `Record` chấp nhận | khi parse bằng `Record`, field E9 là unknown field nên serde bỏ qua | test tách đúng schema (E9 field phải parse bằng `ExtendedRecord`); hành vi lib là đúng vì k12 không có field đó |
| D5 | `golden_set.json` có hash khác nhau giữa Windows và Linux (ecaf6280… vs 7220682b…) | `Path.write_text` dịch `\n` → `\r\n` trên Windows, nên generator không tái lập theo byte | buộc `newline="\n"` ở cả hai chỗ ghi; re-run cho **byte-identical** (7220682b…), đã chứng minh trong run log §13.3 |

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

> **CR-0007 đã RESOLVED ngày 2026-11-07** (Lead): (4) dung sai 1000 ms, (7) strict hex64 — hai điểm
> này đã AMEND vào code (§13.1); (2)(3)(5)(6) được policy B1 xác nhận gián tiếp; (1) dùng alias map
> hiện tại. Chi tiết đối chiếu từng điểm ở §13.4.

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
| B1 | Golden set 100/100 (50 Eq + 50 Neq/Abstain) | **PASS** — 100 pair (seed 42), **100/100** verdict + reason khớp (§13.2) |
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


## 13. B1 — golden set completion (2026-11-07)

### 13.1 Hai AMEND của CR-0007 đã apply

| CR-0007 | Thay đổi code | Commit |
|---|---|---|
| (7) strict hex64 | `Commitment::from_hex` **bỏ** `strip_prefix("0x")`; chỉ 64 ký tự lowercase hex. Unit test `commitments_are_strict_hex64` cover: accept 64 hex, reject `0x`+64, reject `0X`+64, reject 62 ký tự, reject uppercase, reject non-hex | `30d3c47` |
| (4) dung sai 1000 ms | `TIMESTAMP_TOLERANCE_MS = 1000` đặt trong `equiv.rs` (một định nghĩa duy nhất, `lib.rs` re-export); `|Δ| <= 1000` → Eq, `> 1000` → Neq | `30d3c47` |

`cargo test` sau AMEND: vẫn 16 pass (chưa có golden set mới) — không regression.

### 13.2 Phân bổ 100 pair (Lead policy 2026-11-07) và kết quả

| category | kỳ vọng | số pair | cơ sở rule |
|---|---|---:|---|
| `eq_status_alias` | Eq | 10 | §2 alias map (CR-0007(1)) |
| `eq_timestamp_format` | Eq | 10 | §2 timestamp: epoch ms ↔ RFC 3339 cùng instant |
| `eq_optional_absent` | Eq | 10 | §6 + M3: `obligation_ref` vắng cả hai bên |
| `eq_identity_k12` | Eq | 10 | §6 reflexivity (k12) |
| `eq_identity_e9` | Eq | 10 | §6 reflexivity (e9) |
| `neq_mandatory` | Neq | 18 | §6: 9 mandatory field × 2 |
| `neq_cross_field` | Neq | 2 | §3 M7 (bill_period ngoài cửa sổ) |
| `abstain_metadata` | Abstain | 9 | §5/§3 M8: unit / tz / schema_version × 3 |
| `abstain_e9_domain` | Abstain | 3 | §2: E9 domain field thiếu |
| `abstain_mandatory` | Abstain | 3 | §2: mandatory field thiếu (CR-0007(5)) |
| `negative_control` | Neq | 5 | §4 NC1–NC5 |
| `neq_e9_field` | Neq | 5 | §2/§6 E9 domain khác canonical |
| `neq_e9_cross_field` | Neq | 5 | §3 M7 vi phạm cả hai bên |
| **tổng** |  | **100** | **50 Eq / 50 negative** (35 Neq + 15 Abstain) |

Kết quả chạy (nguyên văn run log):

```
### 2. cargo test -- --nocapture
running 7 tests   ... test result: ok. 7 passed; 0 failed
running 2 tests
test golden_set_header_is_final ... ok
golden_set: pairs=100 eq=50 negative=35 abstain=15 mismatches=0
test golden_set_verdicts_match ... ok
test result: ok. 2 passed; 0 failed
running 8 tests   ... test result: ok. 8 passed; 0 failed
```

→ **A2 PASS** (đúng 100 pair, JSON hợp lệ, `status: final`, `seed: 42`), **A4 PASS** (100/100 khớp
verdict **và** reason), **A1 PASS** (17 test, 0 fail), **A3 PASS** (`tests/golden_set_summary.md` có
bảng phân bổ + 10 sample pair full JSON).

### 13.3 Tái lập theo byte (defect D5)

Lần chạy đầu cho thấy hash khác nhau giữa Windows (`ecaf6280…`) và Linux (`7220682b…`) vì
`Path.write_text` dịch `\n`→`\r\n` trên Windows. Đã sửa (buộc `newline="\n"`), và run log chứng minh
re-run **không đổi byte**:

```
before 7220682b93df666159085e4fdf5f0777d09cfa5ba203f947df6a776656c20fa2 tests/golden_set.json
before 53be70dd990c29f5f67538eb01c899c7e86a5c845cc8d6b8be364541f9fbcf54 tests/golden_set_summary.md
generator exit=0
after  7220682b93df666159085e4fdf5f0777d09cfa5ba203f947df6a776656c20fa2 tests/golden_set.json
after  53be70dd990c29f5f67538eb01c899c7e86a5c845cc8d6b8be364541f9fbcf54 tests/golden_set_summary.md
```

Host Windows và container Linux cho **cùng hash** ⇒ pin được theo R4.


### 13.4 CR-0007 — đối chiếu từng điểm (RESOLVED 2026-11-07)

| # | Nội dung | Cách giải quyết | Trạng thái |
|---|---|---|---|
| (1) | alias map `status` chưa đầy đủ | Policy dùng đúng alias hiện tại (`PAID/paid/Paid/pAiD` → COUNTERSIGNED) cho 10 pair Eq. **Không có alias mới nào được cấp** → hiểu là "không có alias khác" cho phạm vi campaign | RESOLVED (theo phạm vi) |
| (2) | mandatory vs optional | Policy dùng đúng cách chia của agent: 9 mandatory (18 pair Neq + 3 pair Abstain) + `obligation_ref` optional (10 pair Eq) + 6 E9 bắt buộc | RESOLVED (gián tiếp) |
| (3) | vị trí metadata | Policy dùng `metadata` per-record với 3 khoá `unit/tz/schema_version` (9 pair Abstain) | RESOLVED (gián tiếp) |
| (4) | dung sai timestamp | **AMEND tường minh**: 1000 ms (`|Δ| > 1000` → Neq) | RESOLVED (tường minh) |
| (5) | reason code khi thiếu field | Policy dùng `Abstain` cho cả missing mandatory và missing E9 domain → giữ `INSUFFICIENT_METADATA` + tên field, không tạo vocabulary mới | RESOLVED (gián tiếp) |
| (6) | M8 "unit scaling" | Policy **bỏ** ví dụ "amount minor-unit string → int"; chỉ dùng normalization có căn cứ §2 ⇒ không có phép quy đổi nào | RESOLVED (tường minh qua C2) |
| (7) | `0x` prefix (agent bổ sung) | **AMEND tường minh**: strict hex64, reject `0x` | RESOLVED (tường minh) |

Ghi chú liêm chính: prompt xác nhận "CR-0007 đã được Lead trả lời (7 điểm + 4 điểm policy C1–C4)"
nhưng nội dung trả lời chỉ được mã hoá **vận hành** trong BƯỚC 1/2 (2 AMEND + phân bổ pair). Vì vậy
(4) và (7) được ghi là tường minh; (2)(3)(5)(6) là "xác nhận gián tiếp qua policy"; (1) là "theo
phạm vi" — nếu ý Lead khác, chỉ cần sửa dòng này + regenerate, không phải sửa code.

### 13.5 Hash & lệnh RECOMPUTE (Lead tự verify)

```
tests/golden_set.json          sha256 7220682b93df666159085e4fdf5f0777d09cfa5ba203f947df6a776656c20fa2
tests/golden_set_summary.md    sha256 53be70dd990c29f5f67538eb01c899c7e86a5c845cc8d6b8be364541f9fbcf54
scripts/gen_boo_golden.py      sha256 f72e340da509cff87c490d5cd11a934c166ee4556fedb84c204261aa44763964
crates/boo/tests/golden_set_test.rs   (test harness, §13.2)
```

Cả ba hash trên là hash của **blob đã commit** (LF), đã kiểm bằng
`git cat-file -p HEAD:<path> | sha256sum` và trùng với working tree sau khi chuẩn hoá LF — nên
`sha256sum` trên một clone mới sẽ cho đúng các giá trị này (R4).

```bash
# 1. sinh lại golden set (seed 42) — phải ra đúng hash trên
.venv/Scripts/python.exe scripts/gen_boo_golden.py
sha256sum crates/boo/tests/golden_set.json          # 7220682b…

# 2. chạy toàn bộ test (host Windows không có link.exe → dùng container như P00.5)
docker exec p005 bash -c 'export PATH=/root/.cargo/bin:$PATH; cd /repo/crates/boo && cargo test --color never -- --nocapture'
# kỳ vọng: 7 lib + 2 golden_set_test + 8 proptests = 17 pass; dòng "golden_set: pairs=100 … mismatches=0"

# 3. chỉ chạy golden set
docker exec p005 bash -c 'export PATH=/root/.cargo/bin:$PATH; cd /repo/crates/boo && cargo test --color never --test golden_set_test -- --nocapture'

# 4. AMEND kiểm chứng
docker exec p005 bash -c 'export PATH=/root/.cargo/bin:$PATH; cd /repo/crates/boo && cargo test --color never commitments_are_strict_hex64'
grep -n "strip_prefix(\"0x\")" crates/boo/src/types.rs    # kỳ vọng: không còn dòng nào
grep -n "TIMESTAMP_TOLERANCE_MS" crates/boo/src/equiv.rs  # kỳ vọng: const = 1_000

# 5. bất biến
git diff p00-close -- py/canon/hashing.py | wc -l          # 0
sha256sum vectors/golden_v1.json                            # 0785c6cc…
git status --short                                          # chỉ còn file của Lead (tex/, business_rules.md)
```

### 13.6 Artefact của bước B1

| File | Vai trò |
|---|---|
| `scripts/gen_boo_golden.py` | generator (seed 42, self-check phân bổ/hex64/schema, LF bắt buộc) |
| `crates/boo/tests/golden_set.json` | 100 pair, `status: final` |
| `crates/boo/tests/golden_set_summary.md` | bảng phân bổ + 10 sample pair full JSON (A3) |
| `crates/boo/tests/golden_set_test.rs` | harness 100 pair (thay `golden_set.rs`) |
| `runs/20261105T235057Z_P01.1-golden-set/run.log` | bằng chứng: tái lập byte + toàn bộ test |


### 13.7 Addendum — P01.1b: spec/code alignment (status alias map + envelope schema)

Mở sau B4 checklist mục 1/8 (Lead phát hiện lệch). Ba thay đổi:

**(a) Alias map ratified — CR-0007(1)** (`types.rs`). `Status::from_alias` thay bảng 4-alias cũ:

| canonical | alias (case-insensitive) |
|---|---|
| `COUNTERSIGNED` | `countersigned`, `paid`, `settled`, `completed` |
| `PROVISIONAL` | `provisional`, `pending`, `awaiting` |
| `DISPUTED` | `disputed`, `rejected`, `failed` |

Giá trị ngoài bảng → `Status::Unknown` ⇒ verdict **`Neq { StatusUnknown }`** (không phải parse
error, không phải Abstain). `Status::parse` (strict, §2) vẫn tồn tại cho caller muốn REJECT.

> **Ghi chú spec-override (cần Lead ghi vào business_rules v1.1):** §2 ghi "status: REJECT when value
> outside enum"; CR-0007(1) ratified đổi thành **Neq**. Bản ratified thắng ở đây (quyết định sau, có
> chữ ký Lead), nhưng `docs/business_rules.md` vẫn là v1.0 và agent **không được sửa** → v1.1 phải
> ghi rõ thay đổi này. `RejectReason::StatusUnknown` được giữ cho `Status::parse`, không còn được
> sinh ra từ deserializer.

**(b) Envelope schema** (`types.rs`). `Record`/`ExtendedRecord` giờ **reject mọi top-level key lạ**
(`RejectReason::SchemaUnknown`): K-12 chỉ nhận 10 field + `metadata`; E9 nhận thêm 6 field miền.
Vì `schema` thuộc **envelope của pair**, một record mang `"schema": "k12"` bị REJECT (trước đây bị
serde bỏ qua im lặng — đúng là lỗ hổng mà B4 mục 8 chỉ ra).

**(c) Test mới** (tổng 12 lib test, +5 so với trước):

| test | nội dung |
|---|---|
| `types::tests::status_alias_map_is_the_ratified_table` | 10 alias × (lower/upper/padded) + 9 assert theo nhóm + 4 giá trị ngoài bảng ⇒ Unknown/UNKNOWN/strict-parse-err |
| `types::tests::records_reject_unknown_top_level_keys` | `schema` trong record ⇒ SchemaUnknown; key lạ; E9 key trong K-12; `metadata` vẫn hợp lệ; E9 record nhận 6 field; E9 + `schema` vẫn bị reject |
| `equiv::tests::status_outside_the_ratified_table_is_neq_status_unknown` | Neq + reason `StatusUnknown`, đối xứng, cả khi 2 bên cùng unknown, và missing ≠ unknown |
| `equiv::tests::ratified_aliases_compare_equal` | `pending` vs `AWAITING` ⇒ Eq; `SETTLED` ⇒ Eq; `rejected` ⇒ FIELD_MISMATCH |
| `equiv::tests::timestamp_tolerance_is_one_second` | 1000 ms ⇒ Eq, 1001 ms ⇒ Neq (CR-0007(4) hồi quy) |
| `proptests::cli_exit_codes_follow_the_contract` (mở rộng) | status `MYSTERY` ⇒ **exit 1 / Neq / StatusUnknown**; record mang `schema` ⇒ exit 3 |

**(d) Golden set regenerate (seed 42, `newline="\n"` giữ nguyên)** — `eq_status_alias` nay lấy
**uniform 10 alias** trải 3 nhóm, mỗi pair ghép với canonical đúng nhóm của nó:

```
EQ-STATUS-01 COUNTERSIGNED -> countersigned      EQ-STATUS-06 PROVISIONAL -> pending
EQ-STATUS-02 COUNTERSIGNED -> paid                EQ-STATUS-07 PROVISIONAL -> awaiting
EQ-STATUS-03 COUNTERSIGNED -> settled             EQ-STATUS-08 DISPUTED    -> disputed
EQ-STATUS-04 COUNTERSIGNED -> completed           EQ-STATUS-09 DISPUTED    -> rejected
EQ-STATUS-05 PROVISIONAL   -> provisional         EQ-STATUS-10 DISPUTED    -> failed
```

**STOP-guard**: phân bổ **không đổi** — 100 pair, 10/10/10/10/10/18/2/9/3/3/5/5/5, 50 Eq / 50
negative (generator `self_check` assert đúng bảng này và đã không báo lỗi).

Hash mới (thay thế số ở §13.5):

```
tests/golden_set.json        581946f7c3fce592312b60e662cf7230be8b473e8a2ad1797bfa1c2e5e3d5d69
tests/golden_set_summary.md  05b70960dcba4f328958374d46c124231c51d69f517c9c2562c35cc8900000f6
scripts/gen_boo_golden.py    ce033f8dc406711cc7f6e0a7223b7932efa5fb678e81838a0b43f1f1af6602e9  (thay f72e340d ở §13.5)
runs/20261106T001429Z_P01.1b-alias-envelope/run.log
                             552e75be50fe0f5217edbffcbf6a319a5749a2e3bd12c9c5c6cb33b65feb13b2
```

**Cross-OS / repeat-run**: generator chạy **2 lần trên Windows + 2 lần trong container Linux** →
cả 4 lần cho **cùng** hash json và summary (bằng chứng ở run log §1 và §4). Không còn phụ thuộc OS
sau khi sửa D5.

**Kết quả test**: `cargo test` = **22 pass** (12 lib + 2 golden_set + 8 proptests), 0 fail,
0 warning; `golden_set: pairs=100 eq=50 negative=35 abstain=15 mismatches=0`.

**Lệnh RECOMPUTE bổ sung**

```bash
# alias map: mọi alias ratified phải canonicalise
docker exec p005 bash -c 'export PATH=/root/.cargo/bin:$PATH; cd /repo/crates/boo && cargo test --color never status_alias_map_is_the_ratified_table'
# envelope: record mang `schema` hoặc key lạ phải bị reject
docker exec p005 bash -c 'export PATH=/root/.cargo/bin:$PATH; cd /repo/crates/boo && cargo test --color never records_reject_unknown_top_level_keys'
# verdict cho status ngoài bảng
docker exec p005 bash -c 'export PATH=/root/.cargo/bin:$PATH; cd /repo/crates/boo && cargo test --color never status_outside_the_ratified_table_is_neq_status_unknown'
# hash ổn định (chạy 2 lần, so sánh)
.venv/Scripts/python.exe scripts/gen_boo_golden.py && sha256sum crates/boo/tests/golden_set.json   # 581946f7…
.venv/Scripts/python.exe scripts/gen_boo_golden.py && sha256sum crates/boo/tests/golden_set.json   # 581946f7…
```

