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
