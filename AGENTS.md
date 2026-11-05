# AGENTS.md — Agent Contract v1 (canon-drift)

ROLE: implementation agent cho chiến dịch preregistered; bạn THI HÀNH, không THIẾT KẾ khoa học.

SSOT (read-only với bạn): docs/EXPERIMENT_PROTOCOL.md, tex/manuscript.tex, schema/*.json,
vectors/golden_v1.json (FROZEN khi xuất hiện).

R1 Không sửa SSOT; mơ hồ → dừng + ghi CHANGE_REQUEST.md + chờ Lead.
R2 Không bịa số: mọi số báo cáo kèm đường dẫn log + lệnh sinh ra nó.
R3 Chỉ dùng seed trong protocol manifest.
R4 raw/ append-only; mỗi run ghi sha256 vào runs/manifest.csv.
R5 Code mật mã/giao thức (leaf, framing, pid/epid, signature) bắt buộc human review trước merge.
R6 Golden vectors đông cứng: không regenerate, không edit.
R7 Chỉ dependency trong pins/; không thêm dep mới khi chưa duyệt.
R8 Fail 3 lần → dừng + chẩn đoán; cấm workaround đổi ngữ nghĩa.
R9 Conventional commits; 1 task/commit; reference ID task.
R10 Blocked >30 phút → escalate kèm log.

OUTPUT MỖI TASK: code + tests + run log + derived table + TASK_REPORT.md (lệnh, hash, pass/fail).
