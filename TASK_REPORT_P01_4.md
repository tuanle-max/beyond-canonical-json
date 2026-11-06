# TASK_REPORT — P01.4 — canonlint CI skeleton (six checks, profile v1)

```
Task:     P01.4 — scripts/canonlint.py, configs/profile_v1.yaml, py/canon/tests/test_canonlint.py,
          Makefile (chỉ thêm target lint-canon)
Branch:   exp/p01   Contract: AGENTS.md (R11 tinh thần: kiểm tiền đề trước khi chạy)
Gate:     không cần P01.2b; B4 chưa ký vẫn chạy được task này (canonlint độc lập schema v1.1)
Status:   COMPLETE — 6/6 PASS (host 3.46 s, container 2.90 s), 3 demo fault injection đúng kỳ vọng
```

## 1. Kết quả

| Check | Nội dung | Host Windows | Container Linux |
|---|---|---|---|
| C1 | profile parse (YAML subset) + pid khớp protocol v1 | PASS 0.00 s | PASS 0.01 s |
| C2 | 7 pin trong manifest == `pins/DIGESTS.json` từng trường | PASS 0.00 s | PASS 0.01 s |
| C3 | 200/200 golden vectors qua `canon.pipeline` | PASS 0.03 s | PASS 0.13 s |
| C4 | 20/20 doc py == js == go (Go leg: container trên host Windows) | PASS 1.06 s | PASS 0.84 s |
| C5 | 35 pair `expected=Neq` của golden set: không pair nào trả `Eq` | PASS 2.36 s | PASS 1.84 s |
| C6 | guard nguồn: 0 `json.dumps(`, 0 `import zoneinfo` trong `py/canon` | PASS 0.01 s | PASS 0.07 s |
| **tổng** | **6/6 PASS** | **3.46 s** | **2.90 s** |

`profile_pid = 5bc0233dbd4c954163d43d4b2dd356bf244d4b613a1b2bc4c92eff12efaca932` (protocol_version 1)

## 2. Manifest `configs/profile_v1.yaml`

* `profile`, `protocol_version: 1`, `schema` (sha256 của **2 file schema hiện tại**), `rules`
  (8 rule id), `pins` (7 trường copy từ `pins/DIGESTS.json`).
* **Không chứa `pid`** (L4): `pid = sha256(JCS(profile))`; giá trị kỳ vọng của protocol v1 nằm ở
  hằng số `EXPECTED_PID_V1` trong `scripts/canonlint.py`, nên sửa profile mà không bump version sẽ
  **fail C1** thay vì tự hợp thức hoá lại.
* Không có PyYAML trong `pins/` ⇒ `canonlint.load_profile` là **loader YAML subset** tự viết
  (comment, scalar top-level, một tầng mapping, list scalar), **fail-closed** kèm số dòng; mọi cú
  pháp khác bị từ chối. Không thêm dependency (R7).

## 3. Ba fault injection (BƯỚC 3, L2)

| Fault | Kỳ vọng | Kết quả |
|---|---|---|
| (i) đổi 1 rule id (`alias.status` → `alias.status_v2`) | lint fail | **FAIL ở C1**: `profile.rules is missing ['alias.status']` |
| (i-b) sửa giá trị không cấu trúc (`rust.toolchain`) | lint fail | **FAIL ở C1**: `pid mismatch` ⇒ cơ chế pid thật sự bắt được thay đổi im lặng |
| (ii) **tamper một leg** (stub hoá `pins/js/canonicalize.js` trong bản sao) | lint fail | **FAIL ở C4**: differential py/js/go bắt được leg lệch |
| (iii) bản sao sạch | lint pass | **PASS cả C1 và C4** |

**Đính chính so với câu chữ BƯỚC 3(ii)** ("thay 1 byte fixture ⇒ C4 fail"): sửa **fixture** *không thể*
làm C4 fail, vì cả ba leg nhận **cùng** document đã sửa và vẫn đồng ý với nhau — nó chỉ đổi output.
Điều C4 phải bắt là **một leg lệch**, nên fault (ii) được làm mạnh lên: thay canonicalizer JS trong
bản sao bằng stub trả về chuỗi sai cố định. Kết quả tất định trên cả hai host (đã chạy 3 lần/host).

Fault được dựng trong `derived/.lint_scratch_test/` (git-ignored) chứ không phải `%TEMP%`, để **Go
leg của C4 trong container nhìn thấy cùng cây** — nếu đặt ngoài repo thì container không mount được
và C4 phải bỏ leg Go (làm yếu chính phép thử). Đây là sai lệch có chủ ý so với câu chữ "%TEMP%".

Ghi chú môi trường: khi **chạy song song** nhiều lệnh nặng vào container (ví dụ funnel + pytest cùng
lúc), leg Go có thể hụt một lần. Guard giữ nguyên nguyên tắc **fail-closed** (không retry); chỉ
*test* có retry 1 lần cho trường hợp `go leg`, và điều này được ghi rõ trong mã.

## 4. Overhead (L3)

```
Windows host, 10 run liên tiếp: 3.13, 2.45, 2.51, 2.86, 2.87, 2.81, 2.67, 2.55, 2.62, 2.93 (s)
mean = 2.74 s · p95 = 2.93 s · max = 3.13 s        (ngân sách L3: mean < 30 s)
container (một run qua make): 2.90 s
```

Thời gian chủ yếu là C4 (Go/JS) và C5 (một batch `docker exec` gọi 35 lần `boo check`), không phải C3.

## 5. Quyết định thiết kế đáng lưu ý

| # | Quyết định | Lý do |
|---|---|---|
| 1 | `EXPECTED_PID_V1` là hằng số trong `canonlint.py`, không nằm trong manifest | giữ L4 (manifest không chứa pid) mà vẫn có regression lock cho profile |
| 2 | C2 so **các pin có trong manifest** và **báo** các trường `DIGESTS.json` không được pin | C2 phải trung thực: 18 trường không pin được liệt kê chứ không im lặng |
| 3 | `rust.cargo_toml_sha256` **bị loại** khỏi profile (ghi chú trong YAML + `PIN_EXCLUSIONS`) | digest đó đã cũ từ P01.1 (thêm serde/regex/proptest vào `crates/boo/Cargo.toml` mà không cập nhật `pins/`); canonlint **không** được hợp thức hoá một digest cũ — đây là **finding mở** (§8.1) |
| 4 | C5 gom 1 `docker exec` cho cả 35 pair | 35 lần docker exec riêng lẻ sẽ vượt ngân sách L3 |
| 5 | C6 chỉ chặn `import zoneinfo` / `from zoneinfo`, không chặn chữ "zoneinfo" trong comment | `transform.py` có comment giải thích **vì sao không dùng** zoneinfo (D6) — guard theo ngữ nghĩa, không theo từ khoá |
| 6 | C4 ghi rõ leg Go chạy ở host nào | host Windows không có Go (Device Guard) ⇒ `container:p005`; trong container ⇒ `host` |

## 6. Acceptance

| Mã | Nội dung | Trạng thái |
|---|---|---|
| L1 | 6 check chạy được, exit code đúng | **PASS** — exit 0 khi 6/6, exit 1 khi có FAIL (`test_exit_code_is_zero_iff_all_pass`) |
| L2 | 3 demo fail/pass đúng kỳ vọng | **PASS** — §3 (+1 fault bổ sung cho cơ chế pid) |
| L3 | overhead mean < 30 s | **PASS** — 2.74 s (Windows), 2.90 s (container) |
| L4 | manifest không chứa pid | **PASS** — `test_profile_does_not_contain_its_own_pid`; `profile_pid` ném lỗi nếu có `pid` |
| L5 | không file cấm chạm | **PASS** — §7 |
| L6 | container skip = 0 cho C4 | **PASS** — `make lint-canon` trong container: 6/6 PASS, Go leg chạy native |

Test suite: `py/canon/tests/test_canonlint.py` = **10 test** (profile, 6 check, 3 fault, guard C6).

## 7. File & hash

```
scripts/canonlint.py                 a961eef172d69972be655e4fadb55223e390c48e11c94965d42f0984a31c3f61
configs/profile_v1.yaml              936143ed99603bed5bb8466904f3521bc7265d187d9bf315a1a33a36523a27f1
py/canon/tests/test_canonlint.py     967f1ef34e82573420b03fe143a37e60c940009222a15b64284d9f914023bf9e
Makefile (chỉ thêm lint-canon)       0fd807be9a2acad9dddc3937d3fa19b3928a2d138549b764da78ccab2e66bdef
```

Không chạm: `py/canon/hashing.py`, `pipeline.py` (trong task này), `transform.py`, `mutators.py`,
`vectors/*`, `schema/*`, `pins/*`, `crates/boo/*`, `tex/*`, `docs/*`.

## 8. Việc mở / cần Lead

1. **`pins/DIGESTS.json` lệch thật**: `rust.cargo_toml_sha256` không còn khớp `crates/boo/Cargo.toml`
   (thay đổi từ P01.1). canonlint cố tình **không** pin trường này. Cần Lead cho phép cập nhật
   `pins/` (agent bị cấm) hoặc chấp nhận trường này ra khỏi profile v1.
2. **`EXPECTED_PID_V1` là hằng số code**: khi protocol §2 được freeze (khối clause của Lead), profile
   có thể phải đổi (rule id mới) ⇒ bump `protocol_version` + tạo `configs/profile_v2.yaml` + hằng số
   mới. Đừng sửa profile v1 tại chỗ — đó chính là điều C1 bảo vệ.
3. **`CONTAINER = "p005"`** đang là hằng số trong `canonlint.py` (đúng môi trường hiện tại); nếu tên
   container đổi thì sửa hằng số (hoặc chuyển sang biến môi trường khi dựng CI thật).
4. **C5 phụ thuộc** `crates/boo/tests/golden_set.json` và binary **release** trong `crates/boo/target`.
   CI sạch phải build release trước (`make rust-init` hiện chỉ build debug) — ghi nhận cho P02.2.
5. `make` không có trên PATH của host Windows này; target `lint-canon` đã được kiểm **trong container**
   (`make lint-canon LINT_PYTHON=python3` → 6/6 PASS). Trên host dùng trực tiếp
   `.venv/Scripts/python scripts/canonlint.py`.



---

## 9. Addendum — P01.4b (2026-11-08): pins refresh, profile v2, hardening

### 9.1 `pins/DIGESTS.json` — làm mới rust digests

| Trường | Trước | Sau |
|---|---|---|
| `rust.cargo_toml_sha256` | `f8fcb0a9…` (cũ từ P00.2) | **`e368070c…`** (khớp `crates/boo/Cargo.toml` hiện tại) |
| `rust.cargo_lock_sha256` | *(chưa có)* | **`11b26116…`** (`crates/boo/Cargo.lock`, đã commit từ P01.1) |
| mọi trường khác | | **giữ nguyên** (đúng chỉ đạo) |

`crates/boo/Cargo.lock` **đã được commit từ P01.1** (`git ls-files` xác nhận) — không cần commit lại;
nay nó được pin bằng sha256.

> Lưu ý trung thực: `pinned_at_utc: 2026-11-05` / `pinned_by: agent-P00.2` **giữ nguyên** theo chỉ đạo
> "giữ nguyên mọi trường khác", nên hai trường metadata đó nay *understate* lần thay đổi cuối. Đề nghị
> Lead cho phép refresh riêng hai trường này (agent không tự sửa vì prompt cấm).

### 9.2 `configs/profile_v2.yaml`

* `protocol_version: 2`, **cùng 8 rule id** như v1, **9 pin** (7 của v1 + `rust.cargo_toml_sha256` +
  `rust.cargo_lock_sha256`), `schema` sha256 không đổi.
* **Số pin là 9, không phải 8**: manifest v1 có 7 pin; thêm 2 digest rust ⇒ 9. Tôi **không bỏ pin nào**
  để đạt con số 8; nếu Lead muốn đúng 8 thì xin chỉ rõ trường nào bị loại.
* `pid(v2) = c8028de1ae1953c8633ba8df2f34583a569fd24de0a353802756c89bcd93fb4e` (`EXPECTED_PID_V2`).
* **`EXPECTED_PID_V1` không bị chạm** và vẫn reproduce `5bc0233d…` — test hồi quy
  `test_profile_v1_is_frozen_and_still_reproduces_its_pid` khoá lại (R2).

### 9.3 Hardening trong `scripts/canonlint.py`

| Thay đổi | Chi tiết |
|---|---|
| `--profile v1\|v2` | mặc định **v2**; C1 kiểm `protocol_version` khớp profile và pid đúng hằng số tương ứng |
| `LINT_CONTAINER` | tên container cho leg Go và batch BOO; mặc định `p005` (`test_container_name_is_configurable`) |
| C2 | so **9 pin** (v2) / 7 pin (v1); không còn `PIN_EXCLUSIONS` |
| C5 | (a) 35 pair `Neq` không được `Eq`; (b) **thêm 15 pair `Abstain` phải trả `Abstain`**; (c) in **`boo_release_sha256`** vào dòng kết quả mỗi lần chạy |
| Makefile | thêm `rust-release` (`cargo build --release`) + `.PHONY`; `lint-canon` ghi rõ cần release trước |

`boo_release_sha256` sau khi build lại: `76b531acd9ef63af3dcc182b4419ae1150e90a0a99b4055bb199d1c1c1e8ba37`
(trước khi rebuild: `d4cb04eb…`), chứng minh C5 thật sự dùng bản release.

### 9.4 Kết quả chạy (2026-11-08)

| Bối cảnh | Kết quả |
|---|---|
| Host Windows, `--profile v2` (mặc định) | **6/6 PASS** 4.61 s |
| Host Windows, `--profile v1` (hồi quy) | **6/6 PASS** 3.65 s |
| Container, `make rust-release` + `make lint-canon LINT_PYTHON=python3` | **6/6 PASS** 3.51 s (C1 `(8 rules, 9 pins)`) |
| Container, `pytest test_canonlint.py` | **13 passed, 0 skipped** |
| Overhead container (10 run) | **mean 3.68 s · p95 3.87 s · max 3.94 s** |

Fault injection vẫn đúng 3 ca (rule-id edit ⇒ C1 fail; silent value edit ⇒ C1 fail `pid mismatch`;
tamper leg ⇒ C4 fail; bản sạch ⇒ PASS) — nay chạy trên **profile v2** trong scratch tree, và bản sao
mang theo cả profile v1 làm đối chứng không đổi.

**Lưu ý môi trường (đã kiểm)**: `make rust-release` trong container cần
`export PATH=/root/.cargo/bin:$PATH`, nếu không `cargo` của apt (1.75) báo lỗi edition 2024. Makefile
giữ `cargo` trần (toolchain do môi trường cung cấp, đúng như `pins/DIGESTS.json → rust.toolchain`);
đây là điều kiện CI phải thoả.

### 9.5 Acceptance P01.4b

| Mã | Nội dung | Trạng thái |
|---|---|---|
| R1 | DIGESTS khớp thực tế từng trường | **PASS** — C2 9/9 trên v2 (`18 DIGESTS fields not pinned` chỉ là thông tin) |
| R2 | v1 pid bất biến | **PASS** — `5bc0233d…` không đổi, có test riêng |
| R3 | 6/6 + fault đúng | **PASS** — v1 & v2 6/6, 13 test (3 fault) |
| R4 | overhead p95 < 30 s | **PASS** — p95 3.87 s (container) |
| R5 | không dependency mới | **PASS** — vẫn chỉ stdlib + `rfc8785` (loader YAML tự viết) |
| R6 | container skip = 0 | **PASS** — 13 passed, 0 skipped |

### 9.6 Hash sau P01.4b

```
pins/DIGESTS.json                  7a24d29e3fd7de22fd9fd19d1ead332ba73b9deafe5e06cdb855dc3e51d5983e
configs/profile_v2.yaml            bbde2fd0c37dfd10fc72236a1d64910d3329ec7044ad0524160540e137e6fd01
scripts/canonlint.py               2db6ef3c06316aba0349cb01ab0f7ea8495c113a7199c3f40010ba2c4a557124
py/canon/tests/test_canonlint.py   f3f04d053e455d7d08fe993e8660f65dbd389ac801e0126efdb33cd65a6a005c
Makefile                           1bb22c3387aee0b4d8e20f99ebab90e4ada91e7866c0e98ec23c18f0a22ca93f
```
