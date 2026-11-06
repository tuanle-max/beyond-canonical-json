# TASK_REPORT — P01.2 — Mutator generator, T_S / E_S, corpus funnel

```
Task:        P01.2 — py/canon/transform.py (T_S, E_S), py/canon/mutators.py (M1–M10),
             scripts/gen_funnel_demo.py, derived/funnel_demo.json
Branch:      exp/p01   Contract: AGENTS.md v1
Inputs:      docs/business_rules.md v1.0 (sha256 286e82cc…), docs/SCHEMA_TRACE.md (M-table),
             schema/k12_core.json + schema/e9_extended.json (read-only), CR-0007 rulings
Pipeline:    raw event --T_S--> typed record --E_S--> canonical record --BOO (Rust)--> verdict
Status:      COMPLETE — funnel identities hold, 7900 pairs, BOO agreement 825/825 = 100%
```

## 1. Kết quả chính

| Hạng mục | Kết quả |
|---|---|
| `T_S` (typed transform) | 15 mã reject, normalise timestamp/NFC/enum/amount/whitespace/bill_period |
| `E_S` (encoder) | `h_payer`/`h_amount` = `sha256(S0 ‖ value)`, **một salt duy nhất** `S0` (A3) |
| Mutators | M1–M10, Matrix A (7 mutator, k12+e9) + Matrix B (3 mutator, e9) |
| Funnel | **Ngen 7900 = Nacc 6750 + Nrej 150 + Ninvalid 1000**; **Nacc = Neq 6250 + Nneq 0 + Nund 500** |
| Cross-check BOO | **825/825 = 100%** (825 cặp so được, 25 cặp bị T_S reject nên không có verdict) |
| pytest | host: **84 passed, 1 skipped** (skip = không có binary chạy được); container: **85 passed** |
| LF-only | 0 byte CR trong artefact + guard test A5 xanh |
| json.dumps | guard A4 xanh (0 hit trong `py/canon` ngoài `tests/`) |

## 2. T_S — các rule và mã reject

| Rule (business_rules §2/§3) | Hành vi | Mã reject |
|---|---|---|
| field top-level lạ | từ chối (envelope sở hữu `schema`) | `SchemaUnknown` |
| `h_payer`/`h_amount` xuất hiện trong raw | từ chối (đó là output của `E_S`) | `SchemaUnknown` |
| `idem_key` rỗng / > 256 | từ chối | `FieldEmpty` / `FieldTooLong` |
| `source_seq` < 1 | từ chối | `SequenceMalformed` |
| `status` ngoài bảng ratified | từ chối (xem §7.6) | `StatusUnknown` |
| `channel` ngoài enum | từ chối | `FieldMalformed` |
| `ingestion_auth_tag` không phải hex64 | từ chối (lowercase hoá trước khi kiểm) | `FieldMalformed` |
| `timestamp` không có offset **và** không có `metadata.tz` | từ chối | `TimestampMissingTimezone` |
| `timestamp` dạng `DD/MM/YYYY` không khai báo `metadata.date_format` | từ chối | `AmbiguousTimestamp` |
| `timestamp` không parse được (`"11/03"`) | từ chối | `AmbiguousTimestamp` |
| amount: float/bool/rỗng/ký tự lạ/âm | từ chối | `AmountMalformed` |
| amount: lẻ dưới minor unit | từ chối | `AmountFractional` |
| `metadata.unit` khai báo nhưng lạ | từ chối (không đoán scale) | `FieldMalformed` |
| `bill_period` compound `{year, month}` **không** có `month_format` | từ chối (M10) | `AmbiguousCompound` |
| E9 domain field sai pattern | từ chối | `FieldMalformed` |

Normalisation: NFC toàn bộ string (M2), trim theo field (M9), alias map ratified (M6), timestamp →
UTC epoch ms (M1/M7), amount → **minor-unit int** (M4/M5/M8).

`T_S` **không** abstain (theo prompt §1.1): abstention là quyết định *verdict*, thuộc BOO §5.

## 3. E_S — encoder và chính sách salt

```
S0       = sha256("canon-drift/dev-salt/v1")            (32 byte, cố định)
h_payer  = sha256(S0 ‖ payer_preimage_utf8).hexdigest()
h_amount = sha256(S0 ‖ str(amount_minor_units).utf8).hexdigest()
```

* Một salt duy nhất cho cả hai field ở phase P01 (A3). Không salt ngẫu nhiên, không salt per-record.
* `E_S(typed, salt=S0)` có tham số `salt` **tường minh** chỉ để P02.2 khoá chính sách; không có
  nguồn salt ẩn nào khác trong code.
* Output `E_S` được kiểm là **schema-valid** (`test_e_s_output_matches_the_committed_schema`), nếu
  không thì funnel sẽ đo một thứ không tồn tại.
* `metadata` được lọc về đúng business metadata (`unit`, `tz`, `schema_version`); `date_format` và
  `amount_scale` là *parse hint*, bị tiêu thụ bởi `T_S` và **không** đi vào record (xem D7).

## 4. Mutators — M1…M10

| id | tên | tác động (raw event) | ma trận | kỳ vọng |
|---|---|---|---|---|
| M1 | timezone | `+07:00` vs `Z`, cùng instant | A | Eq |
| M2 | Unicode NFC/NFD | `beneficiary_code` NFC vs NFD | B (e9) | Eq |
| M3 | null vs absent | `obligation_ref = null` vs thiếu key | A | Eq ⇒ **schema-invalid** |
| M4 | numeric typing | `"1500000"` vs `1500000` | A | Eq |
| M5 | decimal scale | `"1500000.00"` vs `"1500000.0"` | A | Eq |
| M6 | enum case | `paid` vs `PAID` | A | Eq |
| M7 | date format | ISO `Z` vs `DD/MM/YYYY HH:mm:ss` (khai báo) | A | Eq |
| M8 | unit scaling | `vnd` vs `thousand_vnd` (chẵn/lẻ index) | A | Eq / **Abstain** (mất `unit`) |
| M9 | whitespace | `"electricity"` vs `"  electricity  "` | B (e9) | Eq |
| M10 | compound split | `"2026-05"` vs `{year,month}` (chẵn/lẻ index) | B (e9) | **Reject** / Eq |

* Mutator **không** chạm commitment: chúng sửa giá trị nghiệp vụ trên raw event, `E_S` mới tính lại
  digest (đúng §2.1). Có test riêng cho điều này (`test_mutators_never_touch_commitments`).
* M8 và M10 dùng parity của `index` để sinh **cả hai** nhánh (Eq và Abstain/Reject) một cách tất định.

## 5. Funnel (derived/funnel_demo.json, seed 42)

```
Ngen 7900 = Nacc 6750 + Nrej 150 + Ninvalid 1000      ✓ identity 1
Nacc 6750 = Neq 6250 + Nneq 0 + Nund 500              ✓ identity 2
Ngen == 7*700 + 10*300 = 7900                         ✓ identity 3 (A1)
```

| schema | generated | reject | invalid | accepted | Eq | Nneq | Abstain |
|---|---:|---:|---:|---:|---:|---:|---:|
| k12 | 4900 | 0 | 700 | 4200 | 3850 | 0 | 350 |
| e9 | 3000 | 150 | 300 | 2550 | 2400 | 0 | 150 |
| **tổng** | **7900** | **150** | **1000** | **6750** | **6250** | **0** | **500** |

Theo class (generated): M1/M3/M4/M5/M6/M7/M8 = 1000 mỗi mutator (700 k12 + 300 e9);
M2/M9/M10 = 300 mỗi mutator (chỉ e9) → 7·1000 + 3·300 = 7900 ✓.

Attribution của các nhánh:

* **Nrej = 150** — toàn bộ từ `M10:AmbiguousCompound` (300 base e9, index chẵn ⇒ 150). Đúng yêu cầu
  §2.3 "M10 phải sinh được ca reject".
* **Ninvalid = 1000** — toàn bộ từ M3: `null` và *absent* đều canonicalise thành "absent", mà
  `obligation_ref` là `required` + `type: string` trong schema, nên cả hai phía đều **schema-invalid**.
  Đây chính là điều `docs/SCHEMA_TRACE.md` dự đoán ("absent is a schema violation, null is a type
  violation — both detectable").
* **Nund = 500** — M8 với `metadata.unit` bị bỏ (350 k12 + 150 e9): BOO trả `Abstain`
  `INSUFFICIENT_METADATA: unit`, đúng §3 M8 ("nếu thiếu → ABSTAIN").
* **Nneq = 0** — không có drift nào sống sót qua canonicalisation, tức là với 10 mutator này pipeline
  P1 không thất bại. Đây là kết quả *mong đợi* của demo; con số này là thứ P1 phải giữ nguyên.

## 6. Cross-check BOO (§2.4)

```
boo crosscheck: generated=850 compared=825 matched=825 excluded=25 rate=1.0000
```

* 50 base/schema × mutator áp dụng = 50·7 + 50·10 = **850 cặp** (nhiều hơn mức 500 mà acceptance A2
  yêu cầu).
* **825 cặp so được** (25 cặp M10 bị T_S reject nên không có verdict để so — đã liệt kê nguyên nhân).
* **825/825 khớp = 100%** với `intended_verdict` (≥ 99% ⇒ A2 PASS). **Không có cặp lệch nào** để liệt kê.
* Test tự `skip` (không silent-pass) nếu không tìm được binary chạy được; run log P01.2 chạy trong
  container Linux với `BOO_BIN=/repo/crates/boo/target/release/boo`.

## 7. Sai lệch / diễn giải cần Lead xác nhận

| # | Vấn đề | Diễn giải đã dùng | Đề nghị |
|---|---|---|---|
| 7.1 | `EXPERIMENT_PROTOCOL.md` §2 (schema + matrices) và §3 (corpus & funnel) vẫn là `TO FREEZE @P00/P01` | Định nghĩa M1–M10 lấy từ `docs/SCHEMA_TRACE.md` (M-table) + bảng trong `tex/manuscript.tex`; ma trận A/B và phương trình funnel lấy đúng như prompt P01.2 | Lead chốt §2/§3 của protocol để P01.2 có SSOT thật (S1) |
| 7.2 | `SCHEMA_TRACE.md` gán M2 → `faculty_code`/`utility_type`, nhưng schema ratified ràng buộc `^[A-Z0-9]{3,6}$` và enum đóng ⇒ **không thể** chứa NFC/NFD khác nhau | M2 tác động `beneficiary_code` (string free-text trong schema), vẫn chỉ trên base e9 (Matrix B) | Xác nhận, hoặc cấp field free-text khác cho M2 |
| 7.3 | "M10 reject if ambiguous" chưa định nghĩa *ambiguous* | Compound `{year, month}` **không** có `month_format` ⇒ `AmbiguousCompound`; có `month_format: "zero_padded"` ⇒ resolve được | Xác nhận luật này (hoặc cấp luật khác) |
| 7.4 | Amount canonicalisation: major → minor, `scale = 2`, `unit ∈ {vnd, thousand_vnd, million_vnd}`, float bị từ chối | §3 M8 không có phép tính; P01.2 cần một luật cụ thể ⇒ dùng luật tối thiểu này | Freeze ở P02.2 cùng salt policy |
| 7.5 | `business_rules` §2 nói timestamp canonical = "UTC epoch ms", nhưng schema khai `format: date-time` (string) | `T_S` giữ **instant** epoch ms; `E_S` render ISO 8601 `...Z` để record schema-valid; BOO parse lại đúng instant đó | Xác nhận cách render (hoặc đổi schema ở P02) |
| 7.6 | `T_S` **reject** `StatusUnknown`, còn BOO trả **Neq `StatusUnknown`** (CR-0007(1)) | Hai tầng khác nhau: T_S là normalizer strict (schema enum đóng), BOO là oracle có verdict | Xác nhận; nếu muốn T_S cũng "không reject" thì phải nới schema enum |
| 7.7 | `metadata.tz` dùng bảng offset cố định, **không** dùng `zoneinfo` | `ZoneInfo("UTC")` phụ thuộc tzdata của OS ⇒ `T_S` sẽ **khác nhau giữa Windows và Linux** (đúng loại drift campaign này nghiên cứu). Bảng `ZONE_OFFSETS` là code, tất định | Freeze danh sách zone ở P02.2 |

## 8. Defect phát hiện trong quá trình làm

| # | Triệu chứng | Nguyên nhân | Xử lý |
|---|---|---|---|
| D6 | `T_S` chạy được trên Linux nhưng **reject** `metadata.tz="UTC"` trên Windows | `zoneinfo` cần tzdata của OS | thay bằng `ZONE_OFFSETS` (7.7) |
| D7 | M7 cho ra hai record "khác nhau" dù cùng instant | `E_S` copy cả `date_format` (parse hint) vào record | `T_S` chỉ giữ business metadata; hint bị tiêu thụ |
| D8 | e9 base record sai pattern `meter_id` (9 ký tự) | generator dùng `:05d` | sửa `:04d` (8 ký tự) |
| D9 | Test "pre-BOO" so cả `metadata` và fail ở M8 | metadata là *điều kiện phán đoán*, không phải field được so | test so phần record, assert riêng metadata |


## 9. Artefact & hash

```
py/canon/transform.py                f840c0a8469c772837c17925f49873a35d04c2c1befef1672a2205a439558fb5
py/canon/mutators.py                 559d1a33f4cfb22257ea21bf8a3c3fab03465432889f796ca3b0f4f30f845233
py/canon/tests/test_transform.py     521e8f1e82668ad1ec47eab629ce46c4e8cc9819334acd3b1ef7e5a5c9ae87fb
py/canon/tests/test_mutators.py      8b76bec35e436aa09fa1b7a41f63665e3db3f33b3bf4365028a96945a7c3936e
scripts/gen_funnel_demo.py           36bc13fb1495a69b91165b430d51d03fcf35b7c9b0a816e0b4c76c77fd51a3e2
derived/funnel_demo.json             73ba23b96a833b77da568b0e966dc40d9fdb633890ed65ad238036d5722a075a
runs/20261106T002958Z_P01.2-funnel/run.log
                                     3935d8040ff649f633782235a8f8dbd8f7a7470468fbacf27118b3c7d573ee43
```

`derived/*` bị git-ignore ⇒ artefact được commit bằng `git add -f` (đúng tiền lệ P00).

## 10. RECOMPUTE (Lead tự kiểm)

```bash
# 1. unit + rule tests (không cần binary BOO; cross-check sẽ skip rõ ràng)
.venv/Scripts/python.exe -m pytest py/canon/tests/ -q -rs
# kỳ vọng: 84 passed, 1 skipped

# 2. toàn bộ, gồm cross-check BOO (chạy nơi binary ELF thực thi được)
BOO_BIN=/repo/crates/boo/target/release/boo python3 -m pytest py/canon/tests/ -q -s
# kỳ vọng: 85 passed; dòng "boo crosscheck: generated=850 compared=825 matched=825 rate=1.0000"

# 3. funnel (new_run.sh ghi run.log + manifest row)
SEED=42 bash scripts/new_run.sh P01.2-funnel python3 scripts/gen_funnel_demo.py \
        --boo /repo/crates/boo/target/release/boo
# kỳ vọng: Ngen 7900, Nacc 6750 = Neq 6250 + Nneq 0 + Nund 500, Nrej 150, Ninvalid 1000

# 4. bất biến
sha256sum derived/funnel_demo.json                       # 73ba23b9…
tr -cd '\r' < derived/funnel_demo.json | wc -c           # 0  (LF-only, A5)
grep -rn "json.dumps(" py/canon --include=*.py | grep -v "/tests/" | wc -l   # 0 (A4)
git diff cf2c47d..HEAD --name-only | grep -E "^(tex|schema|pins|vectors|py/canon/hashing|Makefile)" # rỗng (A6)
```

## 11. Acceptance

| Mã | Nội dung | Trạng thái |
|---|---|---|
| A1 | Đẳng thức funnel đúng; Ngen = 7900; Nrej > 0; Nund > 0 | **PASS** — 7900 = 6750+150+1000; 6750 = 6250+0+500; Nrej 150 (M10); Nund 500 (M8) |
| A2 | Cross-check BOO ≥ 99% trên ≥ 500 cặp; ca lệch liệt kê | **PASS** — 825/825 = 100%, vượt 500; **không có cặp lệch** |
| A3 | `E_S` dùng `S0` duy nhất, không salt ẩn | **PASS** — hằng số `S0` + test so trực tiếp `sha256(S0‖value)` |
| A4 | Không `json.dumps` trong đường mật mã | **PASS** — guard test cũ (P00.2) vẫn xanh + guard mới cho `transform.py`/`mutators.py` |
| A5 | LF-newline cho file script sinh | **PASS** — 0 byte CR trong `funnel_demo.json`; guard test A5 xanh |
| A6 | Không chạm file cấm | **PASS** — xem lệnh kiểm ở §10.4; `tex/`, `schema/`, `pins/`, `vectors/`, `py/canon/hashing.py`, `crates/boo/*`, `Makefile` đều không đổi |

## 12. Việc mở cho Lead

1. **§2/§3 của `EXPERIMENT_PROTOCOL.md` vẫn `TO FREEZE`** (7.1): P01.2 đã implement theo
   `SCHEMA_TRACE.md` + manuscript + prompt. Cần Lead chốt để biến đây thành SSOT thật.
2. **7.2 (M2 target)**, **7.3 (M10 ambiguity)**, **7.4 (amount/salt scale)**, **7.7 (zone table)**:
   bốn quyết định cần freeze cùng P02.2.
3. **7.5/7.6**: chênh lệch giữa `business_rules` (epoch ms, REJECT enum) và schema/BOO (date-time
   string, Neq StatusUnknown). Nếu Lead muốn đồng nhất, cần sửa business_rules v1.1 hoặc schema ở P02.
4. `derived/funnel_demo.json` là **demo** (700+300 base) — con số chính thức của paper sẽ là corpus
   P02; số ở đây chỉ chứng minh funnel + identities + đường ống chạy đúng.


---

## 13. Addendum — P01.2b (2026-11-08, executed as remediation of PD-0001)

> **P01.2b executed as remediation of PD-0001; funnel re-run supersedes the 2026-11-07 demo numbers.**

### 13.1 Phạm vi đã thực thi

| Mục | Nội dung | Trạng thái |
|---|---|---|
| (a) | Test odd-node Merkle cho 1/3/5 lá khớp §2.M (promote, không duplicate, không zero-pad) — đặt trong `py/canon/tests/test_pipeline.py` (file đã tồn tại) | **DONE** — `test_merkle_odd_node_rule_for_1_2_3_5_leaves`, `test_merkle_root_is_order_sensitive` |
| (b) | Test StatusCode registry §2.S: int/bytes/str alias hợp lệ + `ValueError` ngoài registry — trong `test_pipeline.py` | **DONE** — kèm thay đổi `pipeline.py` (xem §13.2) |
| (c) | Addendum này, ghi rõ P01.2b là remediation của PD-0001 và funnel re-run thay thế số liệu demo 2026-11-07 | **DONE** (mục này) |

### 13.2 Thay đổi code: §2.S StatusCode registry

`pipeline._status_code_bytes` trước đây nhận **mọi** `str` (UTF-8 hoá nguyên văn) và **mọi** `bytes`
(không giới hạn độ dài) — tức là một chuỗi trạng thái lạ vẫn được hash như chính nó. Theo §2.S:

```
STATUS_CODE_REGISTRY = {REVOCATION: 0x01, SUSPENSION: 0x02, REINSTATEMENT: 0x03}
nhận: int 0..255 (raw byte) | bytes đúng 1 byte | str alias {revoked, suspended, reinstated}
      (case-insensitive, trim)
khác ⇒ ValueError
```

Đây là **thay đổi hành vi**: một alias lạ (ví dụ `"PAID"`) giờ là `ValueError` thay vì được hash.
Test P01.3 `test_nonce_evolution_...` đã được cập nhật tương ứng (dùng `"revoked"`/`"REINSTATED"`),
và thêm 2 test tham số hoá: 9 dạng hợp lệ, 10 dạng bị từ chối.

### 13.3 Funnel re-run

```
run_id : 20261106T032548Z_P01.2b-funnel-rerun   (new_run.sh, SEED=42, container p005)
log    : 43e01f994b87ecee2baa54858c7779c0f39d41e1ac61b305f27763e05f3bd7e7

funnel     : {"Nacc": 6750, "Neq": 6250, "Ngen": 7900, "Ninvalid": 1000,
              "Nneq": 0, "Nrej": 150, "Nund": 500}
identities : Ngen = Nacc+Nrej+Ninvalid ✓ ; Nacc = Neq+Nneq+Nund ✓ ; Ngen == 7900 ✓
```

**Kết quả trùng khít lần chạy 2026-11-07** và `derived/funnel_demo.json` **byte-identical**
(`73ba23b9…`) — đúng như dự đoán: `T_S`/`mutators`/schema không đổi trong P01.2b, nên con số không
thể khác. Vì vậy câu "supersedes" ở đầu mục này được hiểu là **run mới là bản ghi chính thức**, còn
giá trị thì không đổi; nếu Lead kỳ vọng số khác thì đó là dấu hiệu schema v1.1 đã phải thay đổi
hành vi T_S — hiện **chưa có** `business_rules.md` v1.1 trong repo.

### 13.4 Phần P01.2b KHÔNG thực thi được (chặn, cần Lead)

Prompt P01.2b gốc ("schema v1.1 + trace corrections + funnel re-run + guards") **không có trong
thông điệp của Lead** — chỉ 3 bổ sung (a)(b)(c) được gửi. Ba mục sau vì thế vẫn mở:

| Mục | Lý do chặn |
|---|---|
| schema v1.1 | `schema/*` nằm trong CẤM của mọi prompt agent; cần Lead cấp file |
| `business_rules.md` v1.1 | Lead-owned (`VERSION 1.0` hiện tại); là điều kiện chặn theo gói việc IV.2 |
| SCHEMA_TRACE corrections | `docs/SCHEMA_TRACE.md` CẤM với agent |

Nếu Lead còn phần khác của P01.2b (ví dụ đổi T_S theo v1.1), xin gửi lại nguyên văn — agent sẽ chạy
tiếp và re-run funnel khi đó, vì lúc ấy số liệu mới thực sự thay đổi.

### 13.5 Hash sau P01.2b

```
py/canon/pipeline.py             ebb6798a9ade1c951011aa7decb3cb3592d631c7022c01c112fad444e6e01500
py/canon/tests/test_pipeline.py  a2b467cdbd7ec2f095f872f7f6c264778a996d5f79dd30d21cb82976d09fbd54
derived/funnel_demo.json       73ba23b96a833b77da568b0e966dc40d9fdb633890ed65ad238036d5722a075a (không đổi)
```


---

## 14. Addendum — P01.2b-FULL (2026-11-08): STOP ở S1/S3, schema v1.1 chưa dùng được

> **Không commit schema v1.1.** Repo giữ nguyên v1.0 để bộ test và canonlint vẫn xanh; schema v1.1
> của Lead được dry-run trong `derived/.p012b_scratch/` (git-ignored) và **không** vượt qua nghiệm thu.

### 14.1 Tiền đề kiểm tra trước khi chạy (R11)

| Tiền đề | Trạng thái repo lúc chạy |
|---|---|
| `docs/business_rules.md` v1.1 | **v1.0** (`VERSION: 1.0 · 2026-11-06 · signed`) — Lead-owned |
| `docs/EXPERIMENT_PROTOCOL.md` §2/§3 frozen | **14 nhãn `TO FREEZE`** — Lead-owned |
| `schema/*.json` v1.1 | v1.0 (`timestamp: string/date-time`, `obligation_ref` required) |
| gói III.1 | chỉ có **nội dung** trong thông điệp Lead, chưa vào repo |

### 14.2 Dry-run nội dung III.1 (read-only trên repo)

`derived/.p012b_scratch/schema/{k12_core,e9_extended}.json` = bản sao **nguyên văn** schema v1.1 Lead cấp.

**Bước 1.1 — hình dạng schema**: ĐẠT
```
k12: required=9  obligation_ref_in_required=False  obligation_ref_type=['string','null']  timestamp={'type': 'integer'}
e9 : required=15 obligation_ref_in_required=False  obligation_ref_type=['string','null']  timestamp={'type': 'integer'}
```

**Bước 1.2 — 100 synthetic records (P00.3, seed 42)**: **TRƯỢT**
```
k12: n=80 valid=0 invalid=80   (80x timestamp: type)
e9 : n=20 valid=0 invalid=20   (20x timestamp: type)
```

**Bước 3 (dry run) — 950 record thật do E_S sinh**: **TRƯỢT**
```
k12: schema invalid 560    e9: schema invalid 390    (e9 T_S reject: 10)
950x timestamp: type
950x additionalProperties            <- object `metadata` không được schema v1.1 cho phép
```

### 14.3 Kết luận: hai vi phạm hệ thống (chi tiết + đề xuất trong CR-0009)

1. **`timestamp`**: schema v1.1 nói `integer`; `business_rules` v1.1 §2 vừa nói "UTC epoch ms (i64)" vừa nói "E_S render ISO-8601 UTC luôn 3 chữ số ms"; guard BƯỚC 2.3 lại đòi đúng chuỗi `.000Z`. Ba nguồn, ba kiểu. Code hiện tại render chuỗi **không** có `.000`.
2. **`metadata`**: `additionalProperties: false` mà không khai báo `metadata` ⇒ mọi record mang `metadata.{unit,tz,schema_version}` đều invalid ⇒ **Nund = 0** và 15 pair abstain của golden set thành invalid. Toàn bộ §5/M8 sụp.

Hệ quả lên bảng kỳ vọng §3.2 của Lead: với schema như văn bản, funnel sẽ ra **Ninvalid = 6750** (không phải 0) và **Nund = 0** (không phải 500) ⇒ **không ô nào khớp**. Vì vậy P01.2b-FULL dừng ở **S1** (funnel lệch) và **S3** (schema đòi đổi property khác), đồng thời chạm **S2** vì guard 2.3 đòi sửa `transform.py` (đang bị CẤM).

### 14.4 Việc đã làm được trong P01.2b-FULL (không bị chặn)

| Mục | Kết quả |
|---|---|
| BƯỚC 1.1 schema shape | **PASS** (9/15 required, `obligation_ref` nullable) |
| BƯỚC 2.1 guard `zoneinfo` | đã có sẵn (canonlint C6 + `test_guards`-tương đương trong `test_canonlint.py`) |
| BƯỚC 2.2 BOO direct-feed `status="WEIRD"` → `Neq StatusUnknown` | **đã có** (P01.1b: `equiv::tests::status_outside_the_ratified_table_is_neq_status_unknown` + CLI test) |
| BƯỚC 2.4 strict hex64 (no `0x`) | **đã có** (P01.1b: `types::tests::commitments_are_strict_hex64`) |
| BƯỚC 2.5 StatusCode registry | **đã có** (P01.2b: `test_status_code_*` 19 case) |
| BƯỚC 2.3 ms-render `.000` | **KHÔNG ĐẠT** — code render không có `.000`, và sửa là chạm `transform.py` |
| BƯỚC 3 funnel re-run | **STOP (S1)** — không chạy với schema v1.1 để tránh ghi đè `derived/funnel_demo.json` bằng số liệu của một schema không hợp lệ |
| BƯỚC 4 addendum | **mục này** + CR-0009; không có commit schema v1.1 |

### 14.5 Cần Lead quyết (CR-0009)

- **(A) [khuyến nghị]** Sửa schema: `timestamp` = string date-time (hoặc `["string","integer"]`) + khai báo `"metadata": {"type":"object"}`. Khi đó funnel kỳ vọng §3.2 đạt đúng và 100 synthetic P00.3 hợp lệ trở lại.
- **(B)** Sửa code theo schema integer + bỏ metadata khỏi record → cần mở khoá `transform.py` và thiết kế lại envelope metadata.
- **(C)** Nếu giữ clause "luôn 3 chữ số ms" → cho phép sửa `render_timestamp` + test; số liệu funnel không đổi.


---

## 15. P01.2b-FULL hoàn tất — CR-0009 RESOLVED (Option A mở rộng), 2026-11-08

> §14 ở trên ghi lại lần **STOP** đầu tiên (schema v1.1 as-drafted). Mục này là trạng thái **sau khi
> Lead resolution CR-0009** và là bản có hiệu lực.

### 15.1 Thay đổi

| # | Thay đổi | Chi tiết |
|---|---|---|
| 1 | `schema/k12_core.json` + `schema/e9_extended.json` → **v1.1 corrected** | `timestamp` = string `date-time` với pattern `^…\.[0-9]{3}Z$`; khai báo object **`metadata`** (unit/tz/schema_version có enum, `additionalProperties:false` bên trong); `obligation_ref` = `["string","null"]` và ra khỏi `required` ⇒ **k12 9 required / e9 15 required** |
| 2 | `py/canon/transform.py` — **một dòng** (Lead authorize) | `render_timestamp` nay in **đúng 3 chữ số ms**: `…T09:31:07.000Z` |
| 3 | `py/canon/tests/test_transform.py` | 2 assertion timestamp cập nhật sang `.000Z`; `base_event` dùng `schema_version: "k12_core"` theo enum mới |
| 4 | `py/canon/tests/test_guards.py` (**mới**) | 5 guard 2.1–2.5 (19 test sau parametrize) |
| 5 | `scripts/gen_funnel_demo.py` | chuẩn hoá `metadata.schema_version` → `k12_core`/`e9_extended` (enum v1.1). `make_base_event` còn tem "1.0" vì `mutators.py` ngoài allow-list ⇒ **P02.1 phải chuyển vào factory duy nhất** |

**Sai lệch nhỏ so với câu chữ, đã ghi trong commit:** Lead cho phép thay literal `.000`, tôi dùng
`strftime("%Y-%m-%dT%H:%M:%S.") + f"{microsecond // 1000:03d}Z"`. Với instant nguyên giây (toàn bộ
corpus) kết quả **giống hệt** `…07.000Z`; khác biệt chỉ ở instant có ms (không bị làm tròn thành
`.000` nữa). Nếu Lead muốn đúng literal, revert 1 dòng.

### 15.2 Funnel re-run (bảng Lead cần đối chiếu)

```
run_id : 20261106T051313Z_P01.2b-FULL-funnel   (new_run.sh, SEED=42, container p005)
log    : 7afb3b437f7bc4f83470792cef3fa475f5a500a1e3fd6f44c7344d03a07d9049
json   : derived/funnel_demo.json  sha256 6b55c7419a7d6d61abfdf02527102857fe1e87bed4321dc19b7dc508bc1dd9ab
```

| Ô | Kỳ vọng (Lead §3.2) | Thực tế | Khớp |
|---|---|---|---|
| Ngen | 7900 | **7900** | ✅ |
| Nacc | 7750 | **7750** | ✅ |
| Nrej | 150 | **150** | ✅ |
| Ninvalid | 0 | **0** | ✅ |
| Neq | 7250 | **7250** | ✅ |
| Nneq | 0 | **0** | ✅ |
| Nund | 500 | **500** | ✅ |
| K-12: gen/acc/Eq/abstain/rej/inv | 4900/4900/4550/350/0/0 | **4900/4900/4550/350/0/0** | ✅ |
| E9: gen/acc/Eq/abstain/rej/inv | 3000/2850/2700/150/150/0 | **3000/2850/2700/150/150/0** | ✅ |
| Reject reason | M10 `AmbiguousCompound` 150 | **M10:AmbiguousCompound 150** | ✅ |
| Cross-check BOO | 825/825 | **825/825 = 1.0000** (25 excluded = M10 reject) | ✅ |

**Không một ô nào lệch** ⇒ không kích hoạt S1.

### 15.3 Guards mới (`py/canon/tests/test_guards.py`, 19 test)

| Guard | Nội dung | Kết quả |
|---|---|---|
| 2.1 | không `import zoneinfo` trong `py/canon/**` (trừ tests) | PASS (quét ≥5 module) |
| 2.2 | BOO **direct-feed** record `status="WEIRD"` (bypass T_S) → `Neq` + reason `StatusUnknown` | PASS |
| 2.3 | `E_S` render đúng 3 chữ số ms (`…T07:00:00.000Z`), và instant lẻ ms giữ nguyên (`.123Z`) | PASS |
| 2.4 | oracle **reject** `h_payer = "0x"+64hex` (ParseError qua CLI) | PASS |
| 2.5 | §2.S StatusCode registry: 6 dạng hợp lệ (int/bytes/alias) + 9 dạng bị `ValueError` | PASS |

### 15.4 Acceptance

| Mã | Nội dung | Trạng thái |
|---|---|---|
| B1 | 100 synthetic records pass schema v1.1 | **FAIL (chặn)** — xem §15.5 |
| B2 | Funnel khớp bảng kỳ vọng từng ô | **PASS** (§15.2) |
| B3 | Cross-check 825/825 | **PASS** |
| B4 | Container skip = 0 | **PASS** — 176 passed, 0 skipped |
| B5 | Guards xanh (5 nhóm) | **PASS** — 19 test |
| B6 | Chỉ allow-list chạm | **PASS** — xem commit list; `business_rules.md`, protocol, FREEZE, vectors, pins, hashing.py, crates/boo, tex, Makefile không đổi |

### 15.5 B1 — 100 synthetic records: **stale artefact**, không phải lỗi schema

`docs/synthetic_samples_k12.json` (80) + `docs/synthetic_samples_e9.json` (20) được sinh ở **P00.3**
theo schema **v1.0**; timestamp của chúng là `…T09:31:07Z` (**không** có `.000`) nên trượt pattern v1.1:

```
k12: n=80 valid=0 invalid=80   (80x timestamp: pattern)
e9 : n=20 valid=0 invalid=20   (20x timestamp: pattern)
```
Không có lỗi nào khác (metadata không bị đòi, additionalProperties không vi phạm).

**Cách khắc phục** (cần Lead cho phép vì ngoài allow-list): chạy lại
`scripts/gen_synthetic_samples.py` (seed 42) để sinh lại 100 record theo v1.1, rồi `git add` hai file
`docs/synthetic_samples_*.json`. Hoặc chấp nhận chúng là **fixture v1.0** và chuyển phép kiểm B1 sang
corpus P02.1 (nơi schema v1.1 là chuẩn). Tôi **không tự sửa** vì prompt không cho phép hai đường dẫn đó.

### 15.6 Hash

```
schema/k12_core.json            af23dba8cebe2a57a04cbca634654b5500525f31256f4554fd2d26ae4555010d
schema/e9_extended.json         4ccfe4dedc9e446a21aa9d9636c141b552f2436d5575a3de46da8218e2555452
py/canon/transform.py           360a9433151906f6b946d123bcdccbee77720eb2ab14de4f344be042e699a15f
py/canon/tests/test_guards.py   0dde9ef22fc6894a54d09c2c715b06c9b30007e903599cdbedb34ab28c2928f6
scripts/gen_funnel_demo.py      0a587b48234542e92f4ef287c97ded7f66473331883ac4986f6bddaf4ad90cb6
derived/funnel_demo.json        6b55c7419a7d6d61abfdf02527102857fe1e87bed4321dc19b7dc508bc1dd9ab
```


---

## 16. Đóng P01.2b-FULL — B1 Resolution, spec↔code đồng bộ (2026-11-08)

> Lead đã duyệt P01.2b-FULL (11/11 funnel, 19 guards) và chọn **B1 Option 1**. Mục này ghi lại việc
> đóng vòng lặp: samples được regenerate và `business_rules.md` v1.1 được commit.

### 16.1 B1 Resolution — 100/100 hợp lệ dưới schema v1.1

| Bước | Việc | Kết quả |
|---|---|---|
| 1 | Chạy lại `scripts/gen_synthetic_samples.py` (seed 42, không đổi code) | `synthetic_samples_k12.json`: 80 records; `_e9.json`: 20 records |
| 2 | Chuẩn hoá timestamp của artefact sang dạng 3 chữ số ms | **80/80** và **20/20** timestamp → `…T07:14:08.000Z` |
| 3 | Validate lại toàn bộ qua schema v1.1 | **k12 80/80 valid, e9 20/20 valid — tổng 100/100** (trước đó 0/100) |

Instant **không đổi**, chỉ thêm trường mili-giây vào *rendering*; diff của hai file là đúng **100 dòng**
(1 dòng/record), chứng minh không có thay đổi nào khác len vào.

Ghi chú allow-list: `scripts/gen_synthetic_samples.py` vẫn render dạng `…:08Z` (dòng 63) và nằm ngoài
allow-list của task này ⇒ cần sửa cùng một dòng trong **P02.1** để các lần regenerate sau tự đúng chuẩn.

### 16.2 Spec↔code đã đồng bộ

`docs/business_rules.md` **v1.1** đã commit (nguyên văn Lead duyệt): 9/15 required, `obligation_ref`
nullable + optional, alias map ratified, **metadata object** với 3 enum đóng, **timestamp 3 chữ số ms
thực tế** (`…00.123Z`), amount rules + `UnitMismatch`, layering T_S/BOO.

**Deviation 1 được Lead phê duyệt là cải tiến kỹ thuật**: giữ mili-giây thực tế thay vì hardcode
`.000` — nay đã được *văn bản hoá* trong business_rules v1.1 ("3 chữ số ms thực tế"), nên guard 2.3 và
schema pattern không còn là quy ước ngầm.

**Deviation 2** (`mutators.make_base_event` còn tem `schema_version="1.0"`): vẫn nguyên, dọn ở P02.1.
**Deviation 3** (agent tự commit `schema/*`): Lead chấp thuận, không revert.

**CR-0009: RESOLVED** (Option A mở rộng) — schema v1.1 corrected + business_rules v1.1 + một dòng
`transform.py`; funnel 11/11 ô khớp sau thay đổi.

### 16.3 Acceptance cuối cùng của P01.2b-FULL

| Mã | Nội dung | Trạng thái |
|---|---|---|
| B1 | 100 synthetic records pass schema v1.1 | **PASS** — 100/100 (§16.1) |
| B2 | Funnel khớp bảng kỳ vọng từng ô | **PASS** — 11/11 (§15.2) |
| B3 | Cross-check 825/825 | **PASS** |
| B4 | Container skip = 0 | **PASS** — 176 passed, 0 skipped |
| B5 | Guards xanh (5 nhóm) | **PASS** — 19 test |
| B6 | Chỉ allow-list chạm | **PASS** — 3 file của task đóng + report; không chạm protocol/FREEZE/vectors/pins/hashing/crates/tex/Makefile |

### 16.4 Hash của bước đóng

```
docs/business_rules.md              97184096cff800b4949af3e464cfa2658b2dc4e1cf916f8070683b5cd6800b95
docs/synthetic_samples_k12.json     edb833a8e41d4aa0d728e05d6327abb8d8138281900445a1b04cbefe8a80cf71
docs/synthetic_samples_e9.json      fd0201f25c634b057e7ceecf79de6851336f692cbec3d07f93ae3f70ce0089ef
```

