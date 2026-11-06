# TASK_REPORT — P01.3 — Pipeline adapters S1 (legacy+v2) & S2 (v1+v2 LP), verifier theo `E_cut`

```
Task:     P01.3 — py/canon/pipeline.py + py/canon/tests/test_pipeline.py
Branch:   exp/p01   Contract: AGENTS.md v1
Inputs:   py/canon/hashing.py (frozen, KHÔNG sửa), vectors/golden_v1.json (read-only, 200 vectors),
          scripts/gen_golden_vectors.py (quy ước encoding của vector)
Gate:     prompt ghi "B4(P01.1) đã ký + P01.2b PASS". Ghi chú của agent: trong repo hiện tại
          docs/SIGNOFFS.md vẫn ghi B4 = OPEN và **không có artefact P01.2b** nào. Task vẫn được
          thực hiện theo chỉ đạo của Lead, nhưng trạng thái giấy tờ này cần Lead cập nhật
          (docs/* nằm ngoài allow-list của P01.3 nên agent không được sửa SIGNOFFS).
Status:   COMPLETE — 200/200 golden vectors, framing fuzz sạch, verifier đúng P3, container 0 skip
```

## 1. Kết quả

| Hạng mục | Kết quả |
|---|---|
| **P1** golden vectors qua pipeline | **200/200 PASS** (40 root_chain, 40 leaf_legacy, 40 internal_node, 40 leaf_v2, 20 s2_leaf_v1, 20 s2_leaf_v2) |
| **P2** framing fuzz | 2000 case seed 42: LP round-trip + **không collision**; và chứng minh v1 *có* ambiguity còn v2 thì không |
| **P3** verifier | legacy batch **không có pid ⇒ accept**; v2 sai pid ⇒ reject `PidMismatch`; v2 thiếu pid ⇒ `PidMissing`; boundary `j == E_cut` ⇒ v2 |
| **P4** container skip | **119 passed, 0 skipped** (run log `runs/20261106T024243Z_P01.3-pipeline/run.log`) |
| **P5** file cấm | không chạm (kiểm ở §7) |
| Test suite | host **118 passed / 1 skipped** (skip = BOO binary không chạy được trên Windows), container **119 passed / 0 skipped** |

## 2. API của `py/canon/pipeline.py`

Không re-implement hash nào: mọi digest đi qua `canon.hashing` (P00.4, frozen). `pipeline` chỉ quyết
định **công thức nào** áp dụng, **cách canonical hoá** pre-image, và **cách verifier chọn format**.

| Nhóm | Hàm | Ghi chú |
|---|---|---|
| framing | `lp_encode`, `lp_decode`, `lp_fields`, `lp_decode_fields` | `uint16_be(len) ‖ payload`, `len ≤ 65535`; decode đòi hỏi tiêu thụ hết buffer |
| canonical | `canonical_record_bytes` (= `F_Π(d)`) | RFC 8785 qua `rfc8785`, không `json.dumps` |
| id | `compute_pid`, `compute_epid` | `sha256(JCS(manifest))`; **manifest chứa `pid`/`epid` ⇒ ValueError** |
| S1 | `s1_leaf_legacy`, `s1_leaf_v2`, `s1_leaf_for_record`, `merkle_root`, `s1_batch_root`, `s1_chain` | leaf legacy từ 4 khoá; v2 = `H(0x00‖0x02‖pid‖F_Π(d))`; chain `H(0x02‖j:u64be‖r_{j-1}‖root)` |
| S2 | `s2_leaf_v1`, `s2_leaf_v2`, `s2_pre_image_body`, `evolve_nonce`, `s2_nonce_chain` | v2 = `H(0x00‖0x02‖epid‖LP(id)‖LP(nonce))`; nonce `H(old‖StatusCode)` |
| verifier | `expected_format`, `verify_batch`, `Verdict` | format do `j` vs `E_cut`; `j < E_cut` ⇒ legacy/v1 |
| classifier | `classify_preconditions`, `differing_preconditions` | khác `BatchID`/`OrderingPolicy`/`TreeAlgo`/`ContextID` ⇒ `unknown` |
| vector | `compute_vector`, `vector_pre_image` | dispatch 6 loại vector của `golden_v1.json` |

### Encoding của vector (kế thừa từ generator P00.4)

`leaf_legacy` và `s2_*` commit **text as text** (`"aa"*32` là chuỗi hex được UTF-8 hoá, đúng như
pilot), còn các trường digest 32 byte (`left/right`, `r_prev`, `merkle_root`, `pid_32`, `epid_32`)
được **hex-decode** về bytes thô. `leaf_v2.canonical_bytes` là hex của JCS bytes. Quy ước này được
test `test_vector_pre_images_hash_to_the_expected_output` khoá lại (SHA-256 của pre-image = expected),
nên nếu ai đổi cách encode thì test đỏ ngay.

## 3. Verifier theo `E_cut`

```
j <  E_cut  ⇒ legacy (S1) / v1 (S2)   — batch KHÔNG có pid; nếu caller truyền pid thì bị bỏ qua
j >= E_cut  ⇒ v2                      — pid/epid tính lại từ manifest, phải khớp claimed
```

Reason code (ổn định): `Ok`, `PidMissing`, `PidMismatch`, `RootMismatch`, `SchemeUnknown`,
`NoRecords`. Root luôn được **tính lại** từ records (S1) hoặc credentials (S2) rồi so với
`batch_root` được claim.

## 4. Framing (P2) — vì sao LP là bắt buộc

```python
s2_leaf_v1("ab", "c") == s2_leaf_v1("a", "bc")      # ⚠ v1 KHÔNG phân biệt được
s2_leaf_v2(epid, "ab", "c") != s2_leaf_v2(epid, "a", "bc")   # v2 tách được nhờ LP
lp_fields("ab","c") != lp_fields("a","bc")
b"ab"+b"c" == b"a"+b"bc"                            # nguồn gốc của ambiguity
```

Đây là minh chứng trực tiếp cho luận điểm "framing ambiguity = silent drift" và là nền cho S2 v2.
Fuzz 2000 case (seed 42) kiểm: round-trip, injectivity (không cặp khác nhau nào ra cùng bytes),
biên `65535`, header/payload truncated, trailing bytes, và số field thiếu.

## 5. Artefact & hash

```
py/canon/pipeline.py                 0efac51163e600c40bdcd0b71382c3e31410a6d603ae4cc3ded265a643495c8c
py/canon/tests/test_pipeline.py      7c94d607470dfd1b714144abe1df639a8ed7de5a52826df25d5e4bcf37acdbd6
runs/20261106T024243Z_P01.3-pipeline/run.log
                                     b90d44012e8ac34fd8904de797946fcf9a418e0003acf7ae676fb076d117116c
vectors/golden_v1.json               KHÔNG đổi (0785c6cc…, read-only)
py/canon/hashing.py                  KHÔNG đổi (frozen P00.4)
```

## 6. RECOMPUTE (Lead tự kiểm)

```bash
# 1. toàn bộ py tests, gồm 200 golden vectors (chạy được trên mọi host)
.venv/Scripts/python.exe -m pytest py/canon/tests/ -q -rs
#    host Windows: 118 passed, 1 skipped (skip = không có BOO binary chạy được)

# 2. bản đầy đủ, 0 skip (container Linux có binary + jsonschema/pytest từ pins)
BOO_BIN=/repo/crates/boo/target/release/boo python3 -m pytest py/canon/tests/ -q -rs
#    kỳ vọng: 119 passed, 0 skipped

# 3. chỉ pipeline (200 vectors + framing + verifier + classifier)
.venv/Scripts/python.exe -m pytest py/canon/tests/test_pipeline.py -q
#    kỳ vọng: 34 passed

# 4. bất biến
sha256sum vectors/golden_v1.json            # 0785c6cc… (không đổi)
git diff p00-close -- py/canon/hashing.py | wc -l     # 0
git diff 5252db7..HEAD --name-only | grep -E "^(hashing|transform|mutators|vectors|schema|pins|crates|tex|Makefile|docs/)"  # rỗng
```

## 7. Acceptance

| Mã | Nội dung | Trạng thái |
|---|---|---|
| P1 | 200/200 golden vectors PASS qua pipeline | **PASS** — `test_golden_vectors_are_200_and_all_match` + 6 test theo từng loại + test pre-image |
| P2 | Framing fuzz sạch, không ambiguity | **PASS** — 2000 case seed 42, injective; và chứng minh v1 ambiguous / v2 không |
| P3 | Verifier reject sai pid, accept legacy | **PASS** — `PidMismatch` / `PidMissing` / `RootMismatch` / boundary `E_cut` / S2 v1+v2 |
| P4 | Container skip = 0 | **PASS** — 119 passed, 0 skipped (run log §5) |
| P5 | Không file cấm chạm | **PASS** — chỉ 3 file trong allow-list bị tạo/sửa (+ `runs/*` theo R4) |

## 8. Ghi chú / cần Lead

1. **Gate giấy tờ**: prompt nói B4(P01.1) đã ký và P01.2b PASS, nhưng `docs/SIGNOFFS.md` trong repo
   vẫn ghi **B4 = OPEN** và không có artefact nào tên P01.2b. Agent không được sửa `docs/*` trong
   task này ⇒ Lead cần cập nhật SIGNOFFS (hoặc chỉ ra artefact P01.2b) để lịch sử khớp.
2. **Quy ước encoding của vector** (§2) là *hợp đồng ngầm* với generator P00.4; đã khoá bằng test
   pre-image. Nếu P02 đổi cách encode (ví dụ commit raw bytes thay vì hex text), phải sinh
   `golden_v2` — **không** sửa `golden_v1`.
3. **Quy tắc Merkle odd-node** (promote node lẻ) là lựa chọn của agent, chưa có trong SSOT
   (`EXPERIMENT_PROTOCOL.md` §2 vẫn `TO FREEZE`). Cần freeze ở P02.2 cùng các mục khác.
4. **`E_cut` là tham số**, test truyền vào như prompt yêu cầu; giá trị thật của corpus sẽ do Lead
   chốt trong protocol §2/§3.
5. **`nonce` evolution**: `StatusCode` nhận `int` (0–255 ⇒ 1 byte), `bytes`, hoặc `str` (UTF-8).
   Quy ước này cũng cần freeze.

