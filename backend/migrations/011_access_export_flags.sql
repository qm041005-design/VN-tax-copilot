-- 011: quyền xuất báo cáo và xuất JSON cấp riêng theo hồ sơ (bảng phân quyền v1.1 Q11, Q11b, Q15).
-- Quyền cũ chỉ là quyền đọc: cả hai cột mặc định false. Chạy lại nhiều lần vẫn an toàn.
BEGIN;
ALTER TABLE IF EXISTS matter_access ADD COLUMN IF NOT EXISTS can_export boolean NOT NULL DEFAULT false;
ALTER TABLE IF EXISTS matter_access ADD COLUMN IF NOT EXISTS can_export_json boolean NOT NULL DEFAULT false;
COMMIT;
