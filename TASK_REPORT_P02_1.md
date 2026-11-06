# TASK_REPORT — P02.1 — Corpus freeze (7900 pairs, schema v1.1)

```
Task:     P02.1 — protocol §2/§3 freeze + 2 tech debts + 7900-pair corpus + seal
Branch:   exp/p02   (tạo từ exp/p01 HEAD = dd685c2; phase P01 đã đóng)
Contract: AGENTS.md v1.1 (R11). CR-0009 RESOLVED. Phase P01 signed by Lead 2026-11-08.
Inputs:   docs/EXPERIMENT_PROTOCOL.md §2/§3 (Lead FROZEN v1.1 text), schema v1.1,
          docs/business_rules.md v1.1, py/canon/{transform,mutators}.py, crates/boo release oracle
Status:   COMPLETE — funnel 11/11 ô khớp EXACTLY, NC 5/5 Neq, corpus sealed 24053f22…
```

## 1. Ba commit

```
32635d6 feat(corpus): generate and seal 7900 pairs v1.1 (P02.1)
6db43a8 chore(protocol): freeze §2/§3 v1.1 per Lead directive + fix generator/mutator tech debt (P02.1)
(HEAD)  docs(report): P02.1 corpus freeze report
```

## 2. Bảng funnel — thực tế vs kỳ vọng §3 FROZEN v1.1

```
run_id : 20261106T061713Z_P02.1-corpus  (new_run.sh, SEED=42, container p005, exit 0)
artefact: derived/corpus_v1.1.json  sha256 24053f221e6c5499272de2bd2c50114f77cb8294107f0c60cba06c491c9de910
```

| Ô | Kỳ vọng §3 | **Thực tế** | Khớp |
|---|---|---|---|
| Ngen | 7900 | **7900** | ✅ |
| Nacc | 7750 | **7750** | ✅ |
| Nrej | 150 | **150** | ✅ |
| Ninvalid | 0 | **0** | ✅ |
| Neq | 7250 | **7250** | ✅ |
| Nneq | 0 | **0** | ✅ |
| Nund | 500 | **500** | ✅ |
| K-12 gen/acc/rej/inv/Eq/Nund | 4900/4900/0/0/4550/350 | **4900/4900/0/0/4550/350** | ✅ |
| E9 gen/acc/rej/inv/Eq/Nund | 3000/2850/150/0/2700/150 | **3000/2850/150/0/2700/150** | ✅ |
| Identity 1 (`Ngen = Nacc+Nrej+Ninv`) | true | **true** | ✅ |
| Identity 2 (`Nacc = Neq+Nneq+Nund`) | true | **true** | ✅ |

**11/11 ô khớp tuyệt đối** — không ô nào lệch, S1 không kích hoạt.
Reject reason duy nhất: `M10:AmbiguousCompound` = 150 (đúng dự phóng của §3).

## 3. Negative controls (S2)

| ID | Verdict | Reason |
|---|---|---|
| NC1-01 (amount) | **Neq** | `FIELD_MISMATCH: h_amount` |
| NC2-01 (payer) | **Neq** | `FIELD_MISMATCH: h_payer` |
| NC3-01 (beneficiary) | **Neq** | `FIELD_MISMATCH: beneficiary_code` |
| NC4-01 (status) | **Neq** | `FIELD_MISMATCH: status` |
| NC5-01 (timestamp) | **Neq** | `FIELD_MISMATCH: timestamp` |

**5/5 Neq, UCR = 0** ⇒ S2 không kích hoạt.

## 4. Corpus artefact

| Thuộc tính | Giá trị |
|---|---|
| Đường dẫn | `derived/corpus_v1.1.json` (3.040.288 byte) |
| sha256 | `24053f221e6c5499272de2bd2c50114f77cb8294107f0c60cba06c491c9de910` |
| Quyền | **read-only** (`chmod 444` + `attrib +R`) |
| Số pair | **7900** (mỗi pair: `id`, `schema`, `mutator`, `class`, `stage`, `verdict`, `reason`, `intended`, `a_sha256`, `b_sha256`) |
| Header pin | seed 42 · protocol §2/§3 FROZEN v1.1 · 2 schema sha256 · `transform_py_sha256` · `mutators_py_sha256` · `boo_release_sha256` |
| Tự kiểm | `matches_expected: true`, cả 2 identity `true`, `negative_controls_all_neq: true` |

Thiết kế: pair **không** lưu nguyên record mà lưu **digest RFC 8785** của hai canonical record — đủ để
audit mọi khẳng định bằng nhau (digest bằng ⟺ record bằng), trong khi record tái lập được từ `seed` +
các hash code đã pin trong header. Nhờ vậy file seal chỉ 3 MB thay vì ~10 MB.

## 5. Hai tech debt đã dọn

| # | Trước | Sau | Kiểm chứng |
|---|---|---|---|
| 1 | `scripts/gen_synthetic_samples.py` dòng 63 render `…:%SZ` (thiếu ms) | `…:%S.` + `{µs//1000:03d}Z` (3 chữ số ms thực tế) | Regenerate 100 sample → **byte-identical** với bản đã commit ở P01.2b (không xuất hiện trong `git status`) ⇒ fix tái lập đúng |
| 2 | `mutators.make_base_event` tem `schema_version="1.0"` (trái enum v1.1) | tem theo enum đã freeze: `k12_core` / `e9_extended` | Validate 100 sample + toàn corpus với schema v1.1: **Ninvalid = 0** |

## 6. Sai lệch so với câu chữ của prompt (2 điểm, đã cân nhắc kỹ)

1. **`metadata.schema_version = "1.1"`** (prompt §1.3) **không thực hiện được**: schema v1.1 và
   business_rules v1.1 (đều Lead-signed) đóng trường này bằng enum `{k12_core, e9_extended}`. Gán
   `"1.1"` sẽ làm **mọi** record schema-invalid ⇒ Ninvalid = 7900, phá vỡ chính bảng §3 mà A3 đòi
   khớp. Đã dùng giá trị đúng enum (= thực thi *ý* "tem phiên bản schema v1.1"); muốn `"1.1"` phải
   sửa enum trong `schema/*` + business_rules (ngoài allow-list của task này) rồi regenerate.
2. **`bash scripts/seal.sh derived/corpus_v1.1.json`** (prompt §3.3) **exit 2**: `seal.sh` chỉ nhận
   **thư mục** (`not a directory`). FREEZE.md quy định file đơn dùng `sha256sum <file>` ⇒ đã dùng lệnh
   đó và ghi lý do vào ô status của bảng freeze. Ô artifact của dòng `corpus_sha` đổi từ `raw/` sang
   `derived/corpus_v1.1.json`: giữ nhãn `raw/` thì bảng sẽ gán hash của một artefact khác cho nhãn cũ.

Ngoài ra: lần chạy đầu (`20261106T061331Z`) **fail exit 1** do lỗi thụt lề trong script — run dir giữ
nguyên trong `runs/` và row tương ứng trong `runs/manifest.csv` để lịch sử trung thực (R4).

## 7. Acceptance

| Mã | Nội dung | Trạng thái |
|---|---|---|
| A1 | Protocol §2/§3 không còn `TO FREEZE`, nội dung khớp văn bản Lead | **PASS** — 0 nhãn trong §2/§3 (nhãn §4–§10 giữ nguyên theo chỉ đạo); sha256 `95850e88…87ca32` |
| A2 | Generator và mutator đã sửa đúng v1.1 | **PASS** — §5 |
| A3 | `derived/corpus_v1.1.json` tồn tại, read-only, pass toàn bộ assertion | **PASS** — 11/11 ô + 2 identity + 5/5 NC |
| A4 | `docs/FREEZE.md` đã cập nhật `corpus_sha` | **PASS** — `24053f22…` + lý do; FREEZE.md sha256 `345093d6…41ae8` |
| A5 | Không file cấm bị chạm | **PASS** — §8 |

## 8. File chạm trong P02.1

```
docs/EXPERIMENT_PROTOCOL.md        (§2/§3 freeze — Lead directive)
scripts/gen_synthetic_samples.py   (dòng 63 — tech debt 1)
py/canon/mutators.py               (schema_version — tech debt 2)
scripts/gen_corpus_p02.py          (mới)
derived/corpus_v1.1.json           (mới, sealed, read-only)
docs/FREEZE.md                     (corpus_sha)
runs/20261106T061331Z + 20261106T061713Z (P02.1-corpus), runs/manifest.csv
TASK_REPORT_P02_1.md               (mới)
```

Không chạm: `vectors/*`, `pins/*`, `py/canon/hashing.py`, `crates/boo/*`, `tex/*`, `Makefile`.

## 9. RECOMPUTE (Lead tự kiểm)

```bash
# 1. bảng funnel + NC từ chính artefact đã seal
python3 -c "import json;d=json.load(open('derived/corpus_v1.1.json'));\
print(d['funnel']);print(d['identities']);print(d['matches_expected']);\
print(d['negative_controls_all_neq']);print(d['pair_count'])"
# kỳ vọng: 7900/7750/150/0/7250/0/500 · hai identity True · True · True · 7900

# 2. seal
sha256sum derived/corpus_v1.1.json    # 24053f22…

# 3. tái lập corpus từ seed + code đã pin (bỏ read-only trước)
chmod 644 derived/corpus_v1.1.json
SEED=42 bash scripts/new_run.sh P02.1-corpus python3 scripts/gen_corpus_p02.py
sha256sum derived/corpus_v1.1.json    # phải trùng hash trên (deterministic)

# 4. protocol freeze
sed -n '13,50p' docs/EXPERIMENT_PROTOCOL.md    # nội dung FROZEN v1.1, không còn TO FREEZE
```

## 10. Còn mở cho P02.2

1. `protocol_sha` trong FREEZE.md vẫn **pending** — nay có thể điền (`95850e88…`) khi Lead chốt P02.2.
2. `pins/*` chưa ghi nhận `schema/*` v1.1 (hash schema hiện nằm trong corpus header; profile v2 chỉ pin
   DIGESTS cũ) — Lead quyết có thêm block `schema` vào `pins/DIGESTS.json` hay không.
3. Salt fixtures F1/F2 (P02.2) và việc seal `raw/` (nếu corpus raw được đưa vào) vẫn chờ.

