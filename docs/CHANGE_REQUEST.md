# CHANGE_REQUEST — ambiguity log (canon-drift)

Any ambiguity in the spec or in the SSOT is recorded here **before** work continues on that
sub-item (AGENTS.md R1, R10). The implementation agent never decides on its own; only the Lead
writes the `Quyết định Lead` field.

## Template (copy for every new CR)

```
ID:            CR-<nnnn>
Ngày:          <YYYY-MM-DD>
Người báo:     <role / agent id>
Mục spec:      <file or section, e.g. docs/EXPERIMENT_PROTOCOL.md §6>
Mô tả mơ hồ:   <what is unclear / contradictory, with evidence: command, log path, output>
Đề xuất:       <concrete options the agent could implement>
Quyết định Lead: PENDING
```

## Index

| ID | Ngày | Trạng thái | Tóm tắt |
|---|---|---|---|
| CR-0001 | 2026-11-05 | OPEN | `pins/package.json` pin `cyberphone/json-canonicalization@1.0.4` không tồn tại trên npm registry |

---
CR-0001 DECISION (Lead, 2026-11-05): Option A approved. S4 (JavaScript) shall be the ES6
reference implementation VENDORED from github.com/cyberphone/json-canonicalization at a
git commit pinned in P00.2 (git-commit pin, NOT npm). pins/package.json shall drop the
unresolvable dependency and become a private manifest pointing to pins/js/PROVENANCE.md.
S5 (Go) shall pin the same repository's Go module via go.mod require @<commit>.
Manuscript pin wording will be amended by the Lead at results-fill stage; agent must not edit tex/.
## CR-0001 — npm pin không resolve được

```
ID:            CR-0001
Ngày:          2026-11-05
Người báo:     implementation agent, task P00.1
Mục spec:      pins/package.json (P00.1 §3.6) — dependency EXACT "cyberphone/json-canonicalization": "1.0.4"
               verification requirement §4.3 — "verify tồn tại pins/node_modules/cyberphone/json-canonicalization"

Mô tả mơ hồ:
  Package name/version ghi trong spec không tồn tại trên public npm registry.
  Bằng chứng (chạy trên host này, ngày 2026-11-05):
    1) npm view '@cyberphone/json-canonicalization' version
       -> npm error code E404  GET https://registry.npmjs.org/@cyberphone%2fjson-canonicalization - Not found
    2) npm view json-canonicalization version
       -> npm error code E404  GET https://registry.npmjs.org/json-canonicalization - Not found
    3) Registry search theo maintainer:
       Invoke-RestMethod 'https://registry.npmjs.org/-/v1/search?text=maintainer:cyberphone'
       -> chỉ trả về: cbor-object, cbor-core  (không có json-canonicalization)
    4) Kiểm chứng registry còn sống trong cùng phiên: npm view express version -> 5.3.0
  Vậy đây KHÔNG phải lỗi mạng: tên/phiên bản trong pin không tồn tại.
  Dependency `rfc8785==0.1.3` (PyPI) thì resolve bình thường -> chỉ nhánh node bị ảnh hưởng.

  Trạng thái thực thi: pins/package.json đã được ghi NGUYÊN VĂN theo spec (chưa sửa),
  `npm install --prefix pins` đã chạy và fail (log: %TEMP%\npm-pins-install.log):
      npm error code EINVALIDPACKAGENAME
      npm error Invalid package name "cyberphone/json-canonicalization" of package
            "cyberphone/json-canonicalization@1.0.4": name can only contain URL-friendly characters.
      npm error A complete log of this run can be found in:
            C:\Users\lemin\AppData\Local\npm-cache\_logs\2026-11-05T14_43_10_628Z-debug-0.log
  Tức là npm từ chối ngay ở tên package (không chỉ 404), nên không có
  pins/node_modules/cyberphone/json-canonicalization -> acceptance A3 (phần node) CHƯA ĐẠT.

Đề xuất:
  (a) Giữ nguyên ý định "JCS reference implementation của cyberphone" nhưng pin bằng
      git URL + commit SHA, ví dụ "cyberphone/json-canonicalization":
      "github:cyberphone/json-canonicalization#<COMMIT_SHA>" (deterministic, cần DIGESTS.json).
  (b) Pin một implementation JCS đã publish trên npm (cần Lead chọn để không đổi ngữ nghĩa).
  (c) Xác nhận lại chính xác tên package + version mà Lead muốn (có thể là artifact nội bộ
      hoặc tarball đính kèm).

Quyết định Lead: PENDING
```

---

## CR-0002 — Path correction for cyberphone JCS reference implementations

```
CR-0002 — Path correction for cyberphone JCS reference implementations
Date: 2026-11-05 · Agent-reported during P00.2 step 2/3
Status: RESOLVED by Lead (Option A, modified 2026-11-05)
Evidence: upstream tree at commit 32a48195b9b20fe67b1795e39e4509f14d860b45
          (git clone https://github.com/cyberphone/json-canonicalization;
           full file listing + `git log --all -- '*jsoncanonicalizer*'`)

Original spec (P00.2 step 2.3):
  ES6 file path: js/src/jsoncanonicalizer.js, js/jsoncanonicalizer.js,
                 es6/jsoncanonicalizer.js
Actual upstream path:
  node-es6/canonicalize.js
  (no file named jsoncanonicalizer.js exists anywhere in the JavaScript tree at any
   commit — the 2.3 fallback "jsoncanonicalizer.js dưới js/ hoặc es6/" cannot match)
Original spec (P00.2 step 3.2):
  Go module: github.com/cyberphone/json-canonicalization/go
Actual upstream module:
  github.com/cyberphone/json-canonicalization  (repo root)
  Import path: webpki.org/jsoncanonicalizer
  Pseudo-version: v0.0.0-20261011152517-32a48195b9b2
  (`go mod download github.com/cyberphone/json-canonicalization/go`
   -> "module github.com/cyberphone/json-canonicalization/go: not a known dependency";
   `go get webpki.org/jsoncanonicalizer@<sha>`
   -> "unrecognized import path ... reading https://webpki.org/jsoncanonicalizer?go-get=1: 404")

Decision: vendor JS verbatim, pin Go module via module proxy with
          go.sum h1: hash as evidence. No source vendoring for Go.
Impact: None on scientific scope. DIGESTS schema extended (see §3 above).
        PROVENANCE.md reflects actual paths.

Lead adjustments (verbatim intent):
  1. JS wrapper shim: PROVENANCE.md must state the vendored file's export style and the
     wrapper import path. Vendored file lives at pins/js/canonicalize.js.
  2. Go: go.mod pins
     require github.com/cyberphone/json-canonicalization v0.0.0-20261011152517-32a48195b9b2
     and go.sum h1: is kept as evidence (sum.golang.org transparency log).
  3. DIGESTS.json js/go blocks use the extended schema
     (vendored_file / wrapper / sha256_vendored / sha256_wrapper; module_path /
     pseudo_version / go_sum_h1).
  4. This CR records the path variance.

Implementation note (agent, evidence-based, no semantic change):
  a) Export style: the vendored file is CommonJS — its last line is
     "module.exports = canonicalize;". The P00.2 wrapper is therefore a plain
     require('../pins/js/canonicalize.js'); no ES-module/browser-global shim is needed.
  b) `import "webpki.org/jsoncanonicalizer"` cannot be satisfied without vendoring Go
     source (which the Lead rejected above): the vanity path does not resolve
     (404 on ?go-get=1), and `replace webpki.org/jsoncanonicalizer => <subdir of another
     module>` is not permitted because that subdirectory carries no go.mod. Therefore
     go/smoke/main.go imports the real in-module path
     `github.com/cyberphone/json-canonicalization/go/src/webpki.org/jsoncanonicalizer`
     and calls jsoncanonicalizer.Transform(...) — the package name and call sites are
     exactly as specified; go.mod still pins the repository module at the pinned commit
     through the module proxy with go.sum h1 evidence.
  c) `go mod edit -require=<path>@<bare-sha>` is not accepted by the go tool
     (it needs path@version), so the require line carries the resolved pseudo-version,
     which encodes commit 32a48195b9b20fe67b1795e39e4509f14d860b45.
```

---

## CR-0003 — P00.3 blocked: inputs absent and source/spec mismatch

```
ID:            CR-0003
Ngày:          2026-11-05
Người báo:     implementation agent, task P00.3
Mục spec:      P00.3 "INPUT FILES" (3 inputs), BƯỚC 1.1–1.3 (extraction + S1/S2/S3),
               BƯỚC 2.3 (jsonschema), BƯỚC 4 (100 sample records), ACCEPTANCE A3/A6

Mô tả mơ hồ: task dừng ở BƯỚC 1. Năm blocker độc lập, mỗi cái đủ để STOP:

  B-1  Ba input được khai báo "đã đặt trong repo" KHÔNG tồn tại (S1/S2 theo nguyên văn):
         Test-Path docs/DR-TEA_IEEE_Access_2026.pdf        -> False
         Test-Path docs/Patent_Application_2026.pdf        -> False
         Test-Path docs/DR-TEA_artifact_samples.json       -> False
       `git log --all --name-only` không có mục nào khớp 'pdf|samples|DR-TEA|Patent';
       `git stash list` rỗng; docs/ chỉ có 6 file .md (business_rules, CHANGE_REQUEST,
       EXPERIMENT_PROTOCOL, FREEZE, SCHEMA_TRACE, SIGNOFFS).

  B-2  §VII-A + Table 14 (bản dò trong máy, xem "Nguồn dò" dưới) KHÔNG chứa schema:
         §VII-A = \subsection{Workloads} (L358) -> mô tả W1 (K-12 SSC, 100.000 events) và
         W2 (secondary-domain, 50.000 events); không liệt kê field nào.
         Table 14 = \label{tab:domain} "Domain transferability (E9)" (L669) có các cột
         Domain | Events | Schema | T_verify,e2e | Throughput; dòng thứ hai chỉ ghi
         "+6 fields" mà KHÔNG nêu tên 6 field.
       => Không thể trích "7 core fields" và "13 fields" từ §VII-A/Table 14 như BƯỚC 1.1 yêu cầu.

  B-3  Sáu tên field miền (semester, faculty_code, university_id, meter_id, bill_period,
       utility_type) KHÔNG xuất hiện ở bất kỳ đâu trong nguồn bài báo: grep cả 6 tên trên
       toàn bộ .tex (75.922 byte) -> 0 hit (các hit "faculty/payer/obligation" là tên tác giả,
       một bullet SLA và header bảng, không liên quan).
       => 6 field này (nếu có thật) phải đến từ artifact repo, không phải từ paper.

  B-4  S3 có khả năng cao đã xảy ra (paper ≠ claim 3):
       Claim 3 (patent) liệt kê data structure của canonical evidence record gồm:
         global event identifier · source sequence number · beneficiary identifier ·
         obligation data structure identifier · entity identity cryptographic commitment ·
         transaction … (còn tiếp)
       Trong khi bảng M1–M10 của spec giả định các field: timestamp · obligation_ref ·
       amount · status · amount (string form) · amount + metadata.
       Hai tập tên KHÔNG trùng nhau.
       Claim 13 cũng KHÔNG nói về "dữ liệu nhạy cảm biểu diễn dưới dạng cam kết từng field";
       claim 13 nói về việc phát hiện state event có source sequence number trong range của
       pre-commit receipt nhưng không dựng được Merkle proof tới final settlement commitment
       (tức là logic omission detection, không phải field-level commitment của dữ liệu nhạy cảm).
       => Đối chiếu 1.3 sẽ FAIL; không được tự "hoà giải" hai nguồn.

  B-5  BƯỚC 4 không thể chạy: không có file 100 sample records ở BẤT KỲ đâu trên máy
       (quét đệ quy Downloads/Documents/OneDrive + toàn repo: chỉ có package.json/tsconfig
       của npm, không có artifact samples). Không được tự sinh 100 record rồi tự validate
       (R2: đó là tạo bằng chứng, không phải kiểm chứng).

  B-6  Dependency: BƯỚC 2.3 yêu cầu dùng `jsonschema.validate`.
         .venv: `pip show jsonschema` -> "Package(s) not found"; `import jsonschema` ->
         ModuleNotFoundError.
         pins/requirements.in chỉ có: rfc8785==0.1.3 / pytest / hypothesis.
         AGENTS.md R7 cấm thêm dependency chưa duyệt, và `pins/*` nằm trong danh sách CẤM
         của P00.3 => cần Lead quyết định (a) cho phép thêm jsonschema vào pins/, hoặc
         (b) cho phép validator không-dependency (tự cài đặt subset draft-07 cần dùng).

Nguồn dò (chỉ đọc, KHÔNG nằm trong repo, không dùng làm nguồn trích xuất):
  C:\Users\lemin\Downloads\01. IEEE Access - Omission-Aware DR-TEA.pdf   (bản PDF hợp lệ)
  C:\Users\lemin\Downloads\01. IEEE Access - Omission-Aware DR-TEA.tex   (75.922 byte; L358, L669)
  C:\Users\lemin\Downloads\03.USPTO_Patent_Application.md                (20.860 byte; claim 3 @L101)
  Không tìm thấy bản DR-TEA_artifact_samples.json tương ứng.

Đề xuất:
  (a) Lead đặt đúng 3 file vào docs/ (đúng tên như spec) — cách duy nhất để BƯỚC 1–4 chạy
      đúng nguyên văn. Nếu paper thật sự không liệt kê field trong §VII-A/Table 14, Lead cần
      chỉ định section/table thay thế hoặc cung cấp danh sách field chuẩn (SSOT).
  (b) Lead cấp danh sách 10 field + 6 field miền dưới dạng một nguồn chuẩn (ví dụ
      docs/SCHEMA_SOURCE.md do Lead viết, hoặc field list trong artifact repo) và cho phép
      agent ghi vào docs/SCHEMA_TRACE.md với trích dẫn tới nguồn đó thay cho PDF.
  (c) Lead cho phép dùng bản .tex/.md trong Downloads làm nguồn trích xuất (thay cho PDF)
      + cung cấp 100 sample records (hoặc cho phép tạo fixture synthetic, ghi rõ là synthetic).
  (d) Tạm hoãn BƯỚC 4: chỉ làm schema + validator + trace khi có nguồn field, đánh dấu
      A3/A6 "deferred".
  Kèm theo mọi phương án: quyết định B-6 (jsonschema pin hay validator không-dependency).

Quyết định Lead: PENDING
```

---

### CR-0003 — Quyết định của Lead (2026-11-05): RESOLVED, Option B

```
Trạng thái:    RESOLVED — Option B (modified)
Quyết định:
  - Chấp nhận các bản file trong thư mục Downloads làm nguồn (tên file không chuẩn):
      C:\Users\lemin\Downloads\01. IEEE Access - Omission-Aware DR-TEA.pdf / .tex
      C:\Users\lemin\Downloads\03.USPTO_Patent_Application.md
  - Danh sách field canonical do Lead cung cấp (10 field K-12 + 6 field miền) được dùng làm SSOT
    cho schema P00.3.
  - Cho phép sinh fixture tổng hợp (synthetic) 100 record, seed 42, có ghi nhãn rõ ràng.
  - APPROVED: thêm dependency `jsonschema>=4.20.0` vào pins/requirements.in và cập nhật
    pins/DIGESTS.json (block "python" mở rộng với "packages").
  - Acceptance A1–A7 giữ nguyên; A3 nay validate docs/synthetic_samples_k12.json (80) +
    docs/synthetic_samples_e9.json (20).

Ghi chú của agent khi thi hành (đã báo Lead, KHÔNG chặn):
  a) Bốn field miền và tên 10 field: KHÔNG tìm thấy trong bất kỳ bản paper nào (0 hit trên 110+
     file .tex) và Table 14 chỉ ghi "+6 fields". Vì vậy schema ghi nguồn là "Lead-authorised
     (CR-0003 B)", không ghi thành trích dẫn trang/khoản (R2).
  b) Câu được dẫn cho §VII-A p.145931 ("The schema differs from W1 by adding six domain-specific
     fields …") không tồn tại trong các bản có trên máy → không đưa vào tài liệu.
  c) Claim 3 của patent dùng bộ nhãn khác (global event identifier, source sequence number,
     beneficiary identifier, obligation data structure identifier, entity identity commitment,
     transaction …) → mapping claim 3 → tên field là diễn giải của Lead, không phải trích dẫn.
  d) Để A1 (10 properties, gồm `ingestion_auth_tag`) và A2 (16 properties) đạt theo nguyên văn:
     - field thứ 10 đặt tên `ingestion_auth_tag` (Lead ghi `ingestion_auth` trong JSON mẫu);
     - e9_extended.json inline 16 properties thay vì `allOf: [$ref k12_core.json]`
       (tương đương ngữ nghĩa, cho phép validate offline độc lập).
     Nếu Lead muốn giữ đúng tên/allOf như JSON mẫu: đổi 1 dòng mỗi file + cập nhật SCHEMA_TRACE.
  e) `python -m canon.schema_validator` cần `py/` trên sys.path: đã thêm
     .venv/Lib/site-packages/canon_drift_py.pth (bước môi trường, không phải dependency mới);
     ngoài ra chạy được bằng `python py/canon/schema_validator.py`.
```

Chi tiết thi hành + bằng chứng: `TASK_REPORT_P00_3.md`, `docs/SCHEMA_TRACE.md`.

---

## CR-0004 — P00.4 blocked at S1: mainnet manifest absent

```
ID:            CR-0004
Ngày:          2026-11-05 (host UTC clock)
Người báo:     implementation agent, task P00.4
Mục spec:      P00.4 "INPUT FILES" + BƯỚC 2 (legacy root-chain validation) + S1
Trạng thái:    OPEN — BLOCKING (task dừng trước BƯỚC 1)

Mô tả:
  docs/drtrea_mainnet_manifest.json KHÔNG tồn tại. Bằng chứng (chạy trên host này):
    Test-Path docs/drtrea_mainnet_manifest.json   -> False
    docs/*.json hiện chỉ có: synthetic_samples_k12.json, synthetic_samples_e9.json (P00.3)
    Quét tên file (manifest|mainnet|batch|cardano|drtrea) trên Downloads/Desktop/Documents/
      OneDrive (depth 3) -> chỉ có manifest của project TREX (trex-experiments/...), không liên quan.
    Quét nội dung 276 file .json/.csv/.txt trong trex-experiments cho 'r_prev'|'merkle_root'|'r_curr'
      -> 0 hit.
    Quét 6 file .json trong Downloads cho đồng thời 'r_prev' và 'merkle_root' -> 0 hit.
  => Không có bản manifest nào trên máy, không chỉ thiếu ở docs/.

  Ghi chú: Lead đã nói trước ở sign-off P00.3 rằng nếu thiếu file này thì agent trigger S1 và
  dừng — đó chính là hành vi đang thực hiện.

Vì sao agent KHÔNG làm trước BƯỚC 1/3/4 (dù chúng không cần manifest):
  a) S1 quy định dừng task; và
  b) về mặt khoa học, BƯỚC 4 freeze 200 golden vectors là bất khả nghịch (R6). Freeze trước khi
     đối chiếu công thức với 30 root-chain thật sẽ đóng băng vĩnh viễn một công thức *chưa được
     kiểm chứng* — đúng loại lỗi mà chính chiến dịch này nghiên cứu. Thứ tự đúng là:
     validate trên dữ liệu thật (BƯỚC 2) -> rồi mới freeze (BƯỚC 3–4).

Câu hỏi thiết kế kèm theo (không chặn, nhưng cần Lead trả lời trước khi freeze):
  Manifest chỉ chứa dữ liệu cấp *root-chain* (j, r_prev, merkle_root, r_curr). Nó KHÔNG kiểm chứng
  được leaf_legacy / internal_node / leaf_v2 / s2_leaf_v1 / s2_leaf_v2 — tức 160/200 vector sẽ do
  chính implementation sinh ra và đối chiếu với chính nó (self-referential: khóa regression, không
  phải bằng chứng độc lập). Nếu muốn golden vectors có giá trị conformance, cần thêm ít nhất một
  vector mồi độc lập cho mỗi công thức (ví dụ một leaf + một internal node có giá trị công bố trong
  artifact repo của pilot DR-TEA), hoặc chấp nhận ghi rõ trong report rằng vectors là regression lock.

Đề xuất (chọn 1):
  (a) Lead đặt docs/drtrea_mainnet_manifest.json (30 batch, đúng 6 field) -> agent chạy P00.4
      nguyên văn (BƯỚC 1–5), freeze sau khi 30/30 khớp.
  (b) Lead cấp thêm fixture độc lập cho 5 công thức leaf/internal/s2 (tối thiểu 1 mỗi loại) ->
      vectors có giá trị conformance thực sự; vẫn cần (a) cho root_chain.
  (c) Lead cho phép làm trước BƯỚC 1 + sinh vectors nhưng KHÔNG freeze (không sửa FREEZE.md,
      không chmod 444) cho tới khi có manifest; đánh dấu A1/A3/A4 "deferred".
  (d) Hoãn P00.4.

Quyết định Lead: PENDING
```


---

## CR-0005 — P00.4 manifest is synthetic, not the Cardano mainnet pilot

```
ID:            CR-0005
Ngày:          2026-11-05 (host UTC clock)
Người báo:     implementation agent, task P00.4
Mục spec:      P00.4 "INPUT FILES" ("30 batch commitments từ DR-TEA Cardano mainnet pilot"),
               A1 (30/30 recomputation match), S2
Trạng thái:    OPEN — P00.6 đã lấy được manifest THẬT nhưng validation bị chặn bởi CR-0006; A1 vẫn chỉ có bằng chứng synthetic

Mô tả (bằng chứng từ chính file được sinh ra):
  CR-0004 báo manifest vắng mặt; Lead sau đó cấp script `lead_gen_manifest.py`. Script này sinh
  dữ liệu TỔNG HỢP, không phải dữ liệu pilot:
    merkle_root  = sha256("synthetic_merkle_<j>")              <- tiền tố literal "synthetic_merkle_"
    tx_id        = "tx_synthetic_<%04d>"
    block        = 13776751 + (j - 1)                          <- đánh số liên tục, không kiểm chứng được
    r_curr       = H(0x02 || j_be8 || r_prev || merkle_root)   <- ĐÚNG công thức root_chain BƯỚC 1.1

  Hệ quả khoa học: vì r_curr được sinh bằng chính công thức đang được kiểm tra, phép so sánh
  30/30 là **kiểm tra nhất quán giữa implementation và generator**, không phải bằng chứng khớp với
  chuỗi DR-TEA Cardano mainnet. Nếu report/manuscript ghi "validated against 30 mainnet batches" thì
  đó là tuyên bố SAI về provenance (R2) — đúng loại lỗi mà chính bài báo nghiên cứu.

  Rủi ro trình bày: tên file `docs/drtrea_mainnet_manifest.json` hàm ý dữ liệu mainnet trong khi nội
  dung tự nhận synthetic (tx_synthetic_…). Người đọc không kiểm tra kỹ sẽ trích dẫn sai.

Đã làm (không chặn tiến độ, và không nói sai):
  - Chạy script Lead nguyên văn; commit cả script (scripts/lead_gen_manifest.py, giữ verbatim) để
    nguồn gốc synthetic là kiểm toán được.
  - derived/legacy_validation.csv: 30/30 match, đúng 5 cột spec (j, tx_id, block, r_curr, match);
    tx_id tự nó ghi "tx_synthetic_".
  - 200 golden vectors đã freeze (sha256 61b551d6…); report ghi rõ chúng là **regression lock**:
    chỉ root_chain có kiểm tra ngoài, và kiểm tra đó cũng chạy trên manifest synthetic.

Đề xuất (chọn 1; (b) là khuyến nghị của agent):
  (a) Giữ tên file hiện tại + nhãn provenance như report này; trước khi viết manuscript thay bằng
      dữ liệu mainnet thật rồi chạy lại BƯỚC 2. Golden vectors KHÔNG cần sinh lại (R6).
  (b) Đổi tên thành docs/drtrea_manifest_synthetic.json (+ sửa script và tham chiếu) để tên phản
      ánh đúng nội dung; khi có dữ liệu thật thì thêm file mainnet riêng, không ghi đè.
  (c) Cấp dữ liệu mainnet thật (30 batch: tx_id, block, merkle_root, r_prev, r_curr) -> agent chạy
      lại validation; nếu lệch thì dừng theo S2, báo cặp lệch, KHÔNG sửa công thức.
  Kèm theo: xác nhận 160/200 vector là regression lock (câu hỏi thiết kế ở CR-0004), hoặc cấp
  fixture độc lập cho leaf_legacy / internal_node / leaf_v2 / s2_leaf_v1 / s2_leaf_v2.

Quyết định Lead: giữ CR-0005 **OPEN**; dữ liệu mainnet thật sẽ được inject ở **P00.5**
                (P00.4 review, 2026-11-05). Vectors đã freeze KHÔNG cần sinh lại. Việc đổi tên
                file (đề xuất (b)) và câu hỏi 160/200 regression-lock CHƯA được quyết.
```
---

## CR-0006 — Real manifest vs. implemented formula mismatch (P00.6)

```
ID:            CR-0006
Ngày:          2026-11-05
Người báo:     implementation agent, task P00.6
Mục spec:      P00.6 BƯỚC 3.2 (mismatch → CR-0006, KHÔNG sửa hashing.py)
Trạng thái:    OPEN — chi tiết đầy đủ trong docs/CR-0006-OPEN.md

Tóm tắt:
  Manifest THẬT đã lấy được (artifact f8c796fb…, results/e7_mainnet_live_manifest.json,
  30 batches, blocks 13.776.751–13.776.801, 30 tx id thật, tổng 50.430 events).
  Chuỗi published roots liên tục và genesis prev_root = 0^64.
  NHƯNG công thức của campaign không tái tạo được bất kỳ root nào: 0/30.

  Nguyên nhân (đã chứng minh, không phải suy đoán):
    artifact Eq. 6  : r_j = MerkleRoot([r_{j-1}] + B_j)      (prev_root là leaf index 0)
    campaign Eq.(§6): r_j = H(0x02 || j || r_{j-1} || MerkleRoot(B_j))
  Tái tạo Eq. 6 của artifact từ seed 42 (scripts/e7_preflight.py dùng random.Random(42),
  30×1681 events, 1 randint/batch) → khớp 30/30 root đã công bố.
  Vậy manifest là thật và tái lập được; khác biệt nằm ở CÁCH CHUỖI HOÁ.

  Divergence đầu tiên (j=0):
    manifest r_j   = 6860e20e18c2ca15c0c4c8e15c50fe6655f45e05a98449108bb2386dd80b1b48
    campaign would = 243b7c29a7ad371aa040374b0603f37bdbf5432420e21169aa61feadd8f14a32

  Phát hiện phụ: manifest KHÔNG công bố MerkleRoot(B_j) (chỉ có chained root + prev link);
  tx_id/block chỉ có trong results/e7_mainnet_live.csv; batch_id 0-based.

Bằng chứng:
  docs/drtea_mainnet_manifest_REAL.json + .provenance.json
  derived/legacy_validation_real.csv        (30 rows, 0/30 match, lý do từng dòng)
  derived/legacy_validation_real_eq6.csv    (Eq.6 30/30, campaign 0/30)
  runs/20261105T224718Z_P00.6-real-manifest/run.log
  runs/20261105T224734Z_P00.6-eq6-audit/run.log

Ràng buộc đã giữ:
  - py/canon/hashing.py KHÔNG bị sửa.
  - CR-0005 vẫn OPEN (bằng chứng A1 vẫn chỉ là synthetic).
  - Synthetic manifest (docs/drtrea_mainnet_manifest.json) giữ nguyên làm regression fixture;
    validator vẫn cho 30/30 trên fixture đó (đã kiểm lại sau khi thêm adapter).

Quyết định Lead: PENDING — xem docs/CR-0006-OPEN.md §7 (re-freeze theo artifact / giữ công thức
                và coi đây là finding / lấy MerkleRoot(B_j) từ tác giả).
```

---

## CR-0007 — business_rules.md v1.0: sáu điểm chưa đủ để implement tất định (P01.1)

```
ID:            CR-0007
Ngày:          2026-11-06
Người báo:     implementation agent, task P01.1
Mục spec:      P01.1 BƯỚC 1/2 + S1 ("rule mơ hồ với một case cụ thể → CR, không tự suy diễn")
Trạng thái:    OPEN — code đã implement theo diễn giải nêu dưới, mỗi điểm đánh dấu CR-0007
               trong crates/boo/src/*.rs và liệt kê ở TASK_REPORT_P01_1.md §8.
Input chặn:    docs/business_rules.md v1.0 (Lead-signed, read-only với agent)

Tóm tắt: sáu điểm dưới đây không suy ra được duy nhất từ v1.0. Agent chọn một diễn giải tối thiểu,
đánh dấu trong code, và KHÔNG tự sửa business_rules.md. Cần Lead xác nhận (hoặc cấp v1.1).

(1) §2 status alias map chưa đầy đủ.
    Spec chỉ cho "PAID/paid/Paid → Countersigned; v.v.". "v.v." không nói alias nào khác tồn tại.
    Diễn giải đang dùng: so khớp ba tên canonical không phân biệt hoa/thường + alias "paid".
    Giá trị khác ("SETTLED", …) → REJECT StatusUnknown.
    Cần: bảng alias đầy đủ, hoặc xác nhận "không có alias nào khác".

(2) §6 dùng "mandatory"/"optional" nhưng §2 không gắn nhãn cho từng field.
    Diễn giải đang dùng:
      mandatory  = idem_key, source_seq, beneficiary_code, h_payer, h_amount, channel,
                   timestamp, status, ingestion_auth_tag (9 field)
      optional   = obligation_ref (M3: "missing → treat as absent")
      E9 domain  = 6 field, coi là BẮT BUỘC khi so sánh theo schema e9 (missing → Abstain)
    Cần: xác nhận cách chia này (nếu obligation_ref là mandatory thì M3 vô nghĩa, nên agent
    hiểu là optional — nhưng phải do Lead chốt).

(3) Business metadata (unit, timezone, schema version) không có vị trí xác định.
    P01.1 §3.1 quy định pair file chỉ có {"a", "b"}; §3 (M8) và §5 lại cần metadata.
    Diễn giải đang dùng: mỗi record có object "metadata" tuỳ chọn
    {"unit", "tz", "schema_version"}; thiếu bất kỳ khoá nào → Abstain INSUFFICIENT_METADATA.
    Cần: chốt vị trí/khoá metadata (per-record hay per-pair) — hiện chỉ hỗ trợ per-record.

(4) §4 NC5 ngụ ý dung sai 1 giây nhưng không phát biểu thành rule.
    "NC5: timestamp khác nhau > 1 giây" ⇒ hai timestamp lệch ≤ 1s được coi là bằng nhau.
    Diễn giải đang dùng: TIMESTAMP_TOLERANCE_MS = 1000 (lệch 1001 ms → Neq).
    Cần: xác nhận dung sai (và đơn vị) — đây là ngưỡng ảnh hưởng trực tiếp UCR.

(5) Missing mandatory field: §2 nói ABSTAIN, §5 chỉ đặt tên reason_code cho metadata.
    Diễn giải đang dùng: dùng chung INSUFFICIENT_METADATA, kèm tên field trong danh sách
    ("INSUFFICIENT_METADATA: status"). Không tạo reason_code mới (tránh bịa vocabulary).
    Cần: hoặc xác nhận, hoặc cấp reason_code riêng (ví dụ INSUFFICIENT_FIELD).

(6) §3 M8 "unit scaling" chưa có ngữ nghĩa số học.
    Spec chỉ nói "chỉ áp dụng nếu metadata unit khai báo rõ; nếu thiếu → ABSTAIN", không nói
    khi CÓ unit thì làm gì (ví dụ quy đổi VND ↔ minor_units trước khi so h_amount).
    Diễn giải đang dùng: không thực hiện quy đổi nào; h_amount là commitment nên chỉ so byte.
    "unit missing → Abstain" vẫn được thực thi như một điều kiện tiên quyết.
    Cần: nếu có quy đổi thì phải cấp công thức; nếu không, xác nhận "unit chỉ là điều kiện
    tiên quyết, không có phép tính".

Ghi chú thêm (không phải CR): §3 nói source_seq đảo lộn là "REJECT ở tầng mutator, không phải BOO"
→ BOO KHÔNG kiểm tra tính đơn điệu của source_seq. Đây là chủ ý của spec, agent giữ nguyên.
```

---

### CR-0007 — Quyết định của Lead (2026-11-07): RESOLVED

```
Trạng thái:    RESOLVED — 7 điểm, 2 AMEND tường minh + 5 xác nhận qua policy B1
Căn cứ:        Lead prompt "P01.1 COMPLETION" (2026-11-07) = policy B1 + 2 AMEND (BƯỚC 1.1, 1.2)
Thi hành:      commits on exp/p01
                 30d3c47 fix(boo): apply CR-0007 amendments (strict hex64, 1000ms tolerance)
                 c9f76de feat(boo): generate 100 golden pairs per Lead-approved policy
                 1df7b9b test(boo): golden set 100/100 verdict match
               kết quả: golden_set: pairs=100 eq=50 negative=35 abstain=15 mismatches=0

Giải quyết từng điểm:
  (1) status alias map      -> dùng alias hiện tại (PAID/paid/Paid/pAiD -> COUNTERSIGNED) cho 10 pair
                               Eq; KHÔNG cấp alias mới ⇒ hiểu là "không có alias khác" (theo phạm vi).
  (2) mandatory vs optional -> xác nhận cách chia của agent: 9 mandatory + obligation_ref optional
                               + 6 E9 bắt buộc khi schema=e9 (18 Neq + 10 Eq + 3 Abstain minh hoạ).
  (3) vị trí metadata       -> per-record {"unit","tz","schema_version"} như đã implement (9 pair).
  (4) dung sai timestamp    -> AMEND tường minh: TIMESTAMP_TOLERANCE_MS = 1000 (|Δ| > 1000 → Neq).
  (5) reason code           -> giữ INSUFFICIENT_METADATA + tên field; KHÔNG tạo vocabulary mới.
  (6) M8 unit scaling       -> không có phép quy đổi; policy đã BỎ ví dụ "amount minor-unit string
                               -> int" ⇒ chỉ dùng normalization có căn cứ §2.
  (7) 0x prefix (agent bổ sung) -> AMEND tường minh: strict hex64, reject "0x"/"0X".

Ghi chú liêm chính của agent:
  - Nội dung trả lời của Lead cho CR-0007 chỉ được mã hoá VẬN HÀNH trong prompt (2 AMEND +
    phân bổ pair), không có văn bản trả lời riêng cho từng điểm. Vì vậy (4) và (7) được ghi là
    "tường minh"; (2)(3)(5)(6) là "xác nhận gián tiếp qua policy"; (1) là "theo phạm vi".
  - Nếu ý Lead khác ở (1)(2)(3)(5)(6): chỉ cần sửa policy + regenerate golden set, KHÔNG phải
    sửa code (trừ (2) nếu obligation_ref thành mandatory, khi đó compare_core phải đổi).
```


---

## Process Deviations

### PD-0001 — P01.3 executed before gate closure

```
PD-0001 — P01.3 executed before gate closure
Recorded: 2026-11-08 · execution date: 2026-11-06
Fact: P01.3 prompt required B4(P01.1)=signed AND P01.2b=PASS; at execution time
SIGNOFFS showed B4=OPEN and no P01.2b artifact existed. Lead issued the gated
prompt without closing the gates; agent executed and later flagged the mismatch.
Impact analysis: pipeline.py imports only canon.hashing + rfc8785 (no transform,
mutators, schema, boo). P01.3 acceptance (200/200 vectors, framing injectivity,
verifier semantics) is independent of P01.2b outputs and of BOO merge state.
No scientific result is invalidated.
Remediation: (1) execute P01.2b now; (2) Lead performs B4 review and signs;
(3) SIGNOFFS updated with actual dates plus this note; no backdating.
Prevention: contract amendment R11 (below).
```

Prevention (Lead-owned, recorded here for traceability): `AGENTS.md` v1.1 adds

```
R11: before starting a gated task the agent must confirm docs/SIGNOFFS.md carries the
     required upstream sign-offs; if any is missing the agent STOPs at class S and
     escalates — it must not infer the gate from the prompt text.
```

Agent note (recorded 2026-11-08): R11 is not yet in the repo's `AGENTS.md` (that file is
Lead-owned and out of the agent's allow-list). P01.2b/P01.4 were executed with the same
precondition check that R11 will formalise, and the check result is reported in
`TASK_REPORT_P01_2.md` (addendum) and `TASK_REPORT_P01_4.md`.


## Spec Errata

### SE-0001 — a differential check cannot be faulted through the shared fixture (P01.4 BƯỚC 3(ii))

```
ID:            SE-0001
Recorded:      2026-11-08
Raised by:     implementation agent, task P01.4 (prompt step 3, fault ii)
Ratified by:   Lead, 2026-11-08 review ("agent đúng, prompt của Lead sai")
Status:        RATIFIED — the strengthened fault is the accepted form; no rollback to the old wording

Original wording (superseded):
  "(ii) thay 1 byte fixture smoke ⇒ C4 fail"

Why it cannot hold:
  C4 compares three implementations on the *same* document set. Editing a byte of the fixture changes
  the input for every leg identically, so Python, JavaScript and Go still agree — only the emitted
  output changes. A shared-input edit can therefore never produce a differential disagreement.

What the fault must do (implemented):
  tamper ONE leg. The demo replaces the scratch copy of pins/js/canonicalize.js with a stub returning
  a fixed wrong canonicalisation, so the JavaScript leg disagrees with Python and Go and C4 fails
  deterministically (verified three times per host, on Windows and in the Linux container).

Consequence recorded for the manuscript (Threats to validity):
  differential checks detect *disagreement between implementations*, not a shared specification
  defect; a set of conformant implementations can agree on a wrong answer. This is precisely why the
  campaign keeps an independent oracle (the Rust BOO, P01.1) and the §4 negative controls.
```

Agent note: the two code-level consequences are in `TASK_REPORT_P01_4.md` §3 and the commit
`test(canonlint): deterministic differential fault injection (P01.4)`.


---

## CR-0009 — Schema v1.1 (III.1) không thể đạt bảng funnel kỳ vọng: 2 vi phạm hệ thống (P01.2b-FULL)

```
ID:            CR-0009
Ngày:          2026-11-08
Người báo:     implementation agent, task P01.2b-FULL
Mục spec:      IV BƯỚC 1.2 + BƯỚC 3.2 (kỳ vọng Ninvalid = 0) và BƯỚC 2.3 (guard ms-render)
Trạng thái:    OPEN — P01.2b-FULL đã STOP ở S1/S3 theo đúng STOP rule, chưa commit schema v1.1

Bối cảnh: Lead cung cấp III.1 (business_rules v1.1, schema v1.1, SCHEMA_TRACE corrections,
protocol §2/§3). Agent dry-run nội dung đó trong derived/.p012b_scratch/ (không chạm schema/*)
trước khi Lead gõ tay. Kết quả: schema v1.1 như văn bản hiện tại KHÔNG THỂ cho Ninvalid = 0.

Đo được (seed 42, pipeline hiện tại, jsonschema Draft7):
  1. 100 synthetic records (P00.3: 80 K-12 + 20 E9) -> valid 0 / invalid 100,
     100% lỗi `timestamp: type`.
  2. 950 record thật do E_S sinh ra -> valid 0 / invalid 950, hai lỗi độc lập:
       950x `timestamp: type`      (E_S render chuỗi ISO-8601, schema đòi integer)
       950x `additionalProperties` (E_S mang object `metadata`, schema đặt
                                    additionalProperties: false mà không khai báo `metadata`)
  => Nếu áp schema này, funnel sẽ ra Ninvalid = 6750 (không phải 0) và Nund = 0 (không còn
     đường abstain nào hợp lệ), tức KHÔNG ô nào của bảng kỳ vọng §3.2 khớp.

Vi phạm (1) — `timestamp`: ba nguồn nói ba kiểu
  - schema v1.1:            "timestamp": {"type": "integer"}
  - business_rules v1.1 §2: canonical form = "UTC epoch ms (i64)"      (khớp schema)
  - business_rules v1.1 §2 "Timestamp render (E_S)": "E_S render ISO-8601 UTC luôn 3 chữ số ms
    (%Y-%m-%dT%H:%M:%S.%3fZ)"                                          (mâu thuẫn schema)
  - guard BƯỚC 2.3 yêu cầu đúng chuỗi đó ("2026-11-08T07:00:00.000Z")  (mâu thuẫn schema)
  Code hiện tại: transform.render_timestamp -> "%Y-%m-%dT%H:%M:%SZ" (chuỗi, KHÔNG có .000).

Vi phạm (2) — `metadata` bị additionalProperties:false loại bỏ
  Toàn bộ cơ chế abstain (§5) và M8 (§3) dựa trên `metadata.{unit,tz,schema_version}`. Schema
  v1.0 không hạn chế additionalProperties; v1.1 thêm `additionalProperties: false` mà không khai
  báo `metadata` ⇒ mọi record có metadata đều invalid ⇒ Nund luôn 0, 15 pair abstain trong golden
  set sẽ thành invalid.

Hệ quả phụ: guard BƯỚC 2.3 (ms 3 chữ số) đòi sửa transform.render_timestamp — trong khi
ALLOW-LIST của P01.2b-FULL cấm sửa transform.py ("trừ khi re-run đòi hỏi 0 thay đổi logic"), và
việc đổi render sẽ làm đỏ test hiện có (`test_e_s_omits_absent_obligation_ref_and_renders_utc`).

Đề xuất (chọn 1; agent nghiêng (A)):
  (A) Sửa SCHEMA cho khớp code + rule "render ISO": `timestamp` = {"type": "string",
      "format": "date-time"} (như v1.0) HOẶC {"type": ["string","integer"]}, và thêm khai báo
      `"metadata": {"type": "object"}` (giữ additionalProperties:false cho phần còn lại).
      ⇒ Bốn ô funnel kỳ vọng sẽ đạt đúng (7750/150/0, 7250/500), và 100 synthetic P00.3 hợp lệ
      trở lại. Nếu giữ chuỗi ISO thì cần thêm quyết định: có bắt buộc ".000" không (xem (C)).
  (B) Sửa CODE cho khớp schema integer: render_timestamp trả int epoch ms + bỏ `metadata` khỏi
      record (đẩy unit/tz/schema_version ra envelope). Việc này sửa transform.py (đang bị cấm),
      đổi toàn bộ E_S output, và làm mất đường abstain ⇒ cần Lead mở khoá transform.py + thiết kế
      lại envelope metadata. Không khuyến nghị trong P01.
  (C) Nếu Lead muốn giữ đúng clause "luôn 3 chữ số ms": cho phép sửa
      transform.render_timestamp sang "%Y-%m-%dT%H:%M:%S.%3fZ" + cập nhật test tương ứng. Số liệu
      funnel KHÔNG đổi (hai vế đổi giống nhau), nhưng phải nới CẤM của BƯỚC 2.3.

Ngoài ra (không chặn nhưng cần Lead):
  - CR-0008 phải ghi thêm: 100 synthetic records của P00.3 được sinh theo v1.0; nếu schema v1.1
    giữ `timestamp` là string như (A) thì chúng vẫn hợp lệ, ngược lại phải regenerate (Lead quyết).
  - `docs/business_rules.md` v1.1 và protocol §2/§3 frozen CHƯA có trong repo tại thời điểm chạy
    (v1.0 và 14 nhãn TO FREEZE) — agent không được ghi hai file đó.
```

---

## CR-0010 — P06 camera-ready: scope adjustments (S2, mining, B4)

Status: **RESOLVED by Lead directive** (6-decision pivot, P06 GO).
Context: reviewer feedback before camera-ready; discrepancies recorded at the P06 reconnaissance pass.

The agent declined to fabricate new experimental data, add a new dependency, or invent pricing; the Lead
therefore adjusted SCOPE (without touching the frozen protocol). Four changes, all prose/tables, no new
measurement and no new dependency:

1. **S2 (M11/M12/M13):** the reviewer asked for a 3,000-pair S2 funnel. NOT executed — the protocol
   freezes only the S1 corpus, and M11–M13 exist only as prose in Sec 4.2, not as a frozen spec (R3).
   Pivot: Sec 5.2 now reports **specification-level validation on the 40 frozen S2 golden vectors**
   (20 `s2_leaf_v1` raw-concatenation + 20 `s2_leaf_v2` length-prefix framing; 40/40 pass, source
   `derived/results/e1_conformance.json`), plus a small table `tab:s2-primitives`. Honesty note: the
   golden set exercises the v1-vs-v2 framing path behind M12 only; M11 (hex case) and M13 (padding) are
   not separately fuzzed, so the text says the full M11–M13 matrix is deferred.

2. **Mining (400 repos):** the reviewer asked for real GitHub scraping. NOT executed (R7 network variance
   and rate-limit; replacing `mining_sha` would break the submitted artifact's reproducibility). Sec 4.4
   and 5.4 wording revised to describe the **synthetic validation cohort** (N=400) that validates the coding
   pipeline and κ estimator; the camera-ready promise is removed.

3. **Baseline B4 (JSON-LD URDNA2015):** rejected as code (R7: new `jsonld` dependency; protocol Sec 6
   freezes only B0–B3 + Proposed). Answered instead with a Discussion paragraph on minimal-dependency
   discipline and the ontology-engineering cost of mapping business semantics (e.g. M8 unit scaling).

4. **Off-chain TCO:** the Lead supplied 2026 pricing constants; `scripts/tco_model.py` hardcodes them with
   in-code citations and emits `derived/results/tco_model.json` plus a LaTeX table `tab:tco-estimation`.
   No `data/generated/` was created — the repo convention (`derived/results` + `runs`, R4) is honoured.

Files changed: `tex/manuscript.tex`, `scripts/fill_manuscript.py`, `scripts/tco_model.py` (new),
`docs/FREEZE.md` (refresh `manuscript_tex_sha`, add `change_request_sha`), `docs/CHANGE_REQUEST.md`.
