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

