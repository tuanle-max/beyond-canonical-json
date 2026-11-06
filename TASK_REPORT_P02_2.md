# TASK_REPORT — P02.2 — Salt fixtures F1/F2 + protocol freeze

```
Task:     P02.2 — salt fixtures (F1 locked, F2 independent), protocol_sha freeze, corpus re-verify
Branch:   exp/p02   Contract: AGENTS.md v1.1
Inputs:   docs/EXPERIMENT_PROTOCOL.md (§2/§3 FROZEN v1.1), derived/corpus_v1.1.json (sealed P02.1)
Status:   COMPLETE — 8/8 salts verified, protocol_sha filled, corpus unchanged, A1–A4 PASS
```

## 1. Hai commit

```
feat(salts): define F1 locked and F2 independent salt fixtures (P02.2)
docs(freeze): update protocol_sha and verify corpus_sha (P02.2)
```

## 2. Salt fixtures (`derived/salt_fixtures.json`, 2686 byte, **read-only**)

Constructor: `salt = sha256(utf8(pre_image))` → lowercase hex64. Mỗi salt lưu kèm `pre_image`, nên
giá trị **tự kiểm** được (`sha256(pre_image) == salt`) mà không phải tin script.

| Key | pre-image | sha256 |
|---|---|---|
| `f1.payer_salt` | `canon-drift/f1-payer-salt/v1` | `ce744ba58907aaea51895e94e30753ba5aa2a960862a635b061dee995f34c7b9` |
| `f1.amount_salt` | `canon-drift/f1-amount-salt/v1` | `33712e05bd1f440d7bf23bdac9530961c59ba0e3524e10b83c0606dc81c2dff3` |
| `f2.py.payer_salt` | `canon-drift/f2-py-payer-salt/v1` | `e333bb109291d429c1133a5cd05ec531ba8da0ebcd883b286d5f9e463911552b` |
| `f2.py.amount_salt` | `canon-drift/f2-py-amount-salt/v1` | `b97eb5849ec83ac659c6d44b41578131d7c03e89edd1e9b9c15a5f106a5c1cd0` |
| `f2.js.payer_salt` | `canon-drift/f2-js-payer-salt/v1` | `06f2c15790a23f995c9ed5ca0b8451ff8ed90a0c0e2d1eb357766e38b4e8a90f` |
| `f2.js.amount_salt` | `canon-drift/f2-js-amount-salt/v1` | `ab81dbf897ffe8555b456e4829bce02df1f38e6ccbfa9e64071211be36943d47` |
| `f2.go.payer_salt` | `canon-drift/f2-go-payer-salt/v1` | `bc13fcb045b5e18b085a2609f89a3a879cd1d5d2d6ed36093b5ed50c426ba53e` |
| `f2.go.amount_salt` | `canon-drift/f2-go-amount-salt/v1` | `63c2eed3b6f954d291845724d5825f00d7f7c01b2da8510966b9b5a8e74ca67d` |

* **F1 (locked)**: một cặp salt dùng chung cho cả ba implementation — chế độ mà pipeline *phải* đồng ý
  byte-for-byte, không có drift do salt.
* **F2 (independent)**: mỗi implementation một cặp salt (mô phỏng ba nhóm không phối hợp) — chế độ tạo
  divergence do salt giữa các implementation cùng tuân thủ spec.

`verify()` của script kiểm: đúng **8** salt, tất cả lowercase hex64, `sha256(pre_image)` khớp, payer ≠
amount trong từng bộ, F1 và F2 không trùng nhau, `seed == 42`, `freeze_date` đúng.

## 3. Một quyết định nhỏ (đã cân nhắc): `freeze_date` là hằng số, không phải `datetime.now()`

Prompt yêu cầu metadata có "timestamp"; tôi dùng **hằng số `2026-11-08`** thay vì giờ chạy, để
regenerate cho **byte-identical** (đã kiểm: `build()` trong bộ nhớ == file trên đĩa). Một artefact
"frozen" mà byte phụ thuộc thời điểm sinh thì không seal được ý nghĩa (R4). Nếu Lead muốn timestamp
động, đổi 1 dòng + chấp nhận hash đổi mỗi lần regenerate.

## 4. FREEZE.md

| Dòng | Trước | Sau |
|---|---|---|
| `protocol_sha` | `pending` | **`95850e884dad6d6b1eeb4624208194df286c1573dfab28633b58b4537e87ca32`** (chốt theo Lead directive 2026-11-08; ghi rõ §2/§3 frozen còn §1, §4–§10 vẫn `TO FREEZE`, nên mọi sửa đổi sau đó phải tạo bản freeze mới) |
| `corpus_sha` | `24053f22…` (P02.1) | **không đổi** — đã trỏ đúng `derived/corpus_v1.1.json` |
| `manuscript_tex_sha` | `pending` | **pending** — thuộc N1 (Lead), ngoài phạm vi A2 |

`docs/EXPERIMENT_PROTOCOL.md` **không bị sửa** trong task này, nên `sha256` vẫn khớp giá trị đã ghi
(đây là điểm dễ sai nhất: ghi hash rồi lỡ tay sửa file là sai ngay).

## 5. Validation (BƯỚC 3)

| Kiểm tra | Kết quả |
|---|---|
| `gen_salt_fixtures.py --check` | **RESULT: PASS** (8 salt, hex64, pre-image khớp, đủ ràng buộc) |
| Rebuild == file (determinism) | **identical: True** |
| Salt file quyền | **read-only** (`chmod 444` + `attrib +R`) |
| `derived/corpus_v1.1.json` (A3) | sha256 **`24053f22…`** không đổi, vẫn **read-only** ⇒ S1 không kích hoạt |
| Protocol hash khớp FREEZE | **PASS** — `95850e88…` ở cả file và bảng |

## 6. Acceptance

| Mã | Nội dung | Trạng thái |
|---|---|---|
| A1 | `derived/salt_fixtures.json` tồn tại, read-only, đúng 8 salt hex64 | **PASS** |
| A2 | FREEZE.md có `protocol_sha` + `corpus_sha` hợp lệ, không còn pending cho hai dòng đó | **PASS** (chỉ `manuscript_tex_sha` còn pending — thuộc Lead/N1) |
| A3 | `derived/corpus_v1.1.json` bất biến | **PASS** — `24053f22…`, read-only |
| A4 | Không file cấm nào bị chạm | **PASS** — chỉ `scripts/gen_salt_fixtures.py` (mới), `derived/salt_fixtures.json` (mới), `docs/FREEZE.md`, `docs/SIGNOFFS.md` (ghi sign-off P02.1) |

## 7. Hash

```
derived/salt_fixtures.json        d5565ac4faf5563726246f8c4be7d45ec216a47ac65d9fcb14dfe410580578e0
scripts/gen_salt_fixtures.py      66820b4830283c6aa57d2bbaaefc4feb0cd5b131bd025e0643744e0deeca68a4
docs/FREEZE.md                    4d6f555964b396545e71d2ec6d84d507738aee70186f174dc0769f9204be9a08
docs/SIGNOFFS.md                  78abadb33b1f680e7e9fea4cb4b021c2f28338809aec8e27f3ca0ed6d44fdc80
docs/EXPERIMENT_PROTOCOL.md       95850e884dad6d6b1eeb4624208194df286c1573dfab28633b58b4537e87ca32 (không đổi)
derived/corpus_v1.1.json          24053f221e6c5499272de2bd2c50114f77cb8294107f0c60cba06c491c9de910 (không đổi)
```

## 8. RECOMPUTE (Lead tự kiểm)

```bash
# 1. salt fixtures: 8 giá trị, tự kiểm bằng pre-image
.venv/Scripts/python.exe scripts/gen_salt_fixtures.py --check        # RESULT: PASS
python3 -c "import json;d=json.load(open('derived/salt_fixtures.json'));print(len(d['salts']))"  # 8

# 2. FREEZE.md
grep -E 'protocol_sha|corpus_sha' docs/FREEZE.md
sha256sum docs/EXPERIMENT_PROTOCOL.md        # phải bằng protocol_sha ở trên
sha256sum derived/corpus_v1.1.json           # phải bằng corpus_sha ở trên

# 3. corpus vẫn read-only
ls -l derived/corpus_v1.1.json               # -r--r--r--
```

## 9. Ghi chú quan trọng cho P03 (mở khoá)

1. **Salt chưa được *dùng* trong corpus P02.1**: corpus đang commit bằng **S0** của P01
   (`sha256("canon-drift/dev-salt/v1")`) vì `transform.E_S` hard-code `salt=S0`. P02.2 chỉ *định nghĩa*
   F1/F2. Để chạy E1–E5 cần **tham số hoá salt** trong `E_S` — việc này chưa được phép ở task này, ghi
   lại để Lead mở đúng allow-list ở P03.
2. `protocol_sha` đã chốt khi §1, §4–§10 còn `TO FREEZE`; lần freeze §4–§10 sau sẽ đổi hash ⇒ cần bản
   ghi freeze mới.
3. `manuscript_tex_sha` vẫn pending (N1, Lead).
4. **SIGNOFFS**: mục "P02.1 Sign-off (Lead, 2026-11-08)" đã được ghi lại **nguyên văn** lời Lead (verdict
   + 2 deviation được duyệt); agent chỉ thêm dòng *scope/reproduction* và ghi rõ nguồn transcribe — không
   tự đặt chữ ký nào khác.

