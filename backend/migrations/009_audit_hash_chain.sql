-- 009: nhật ký chống sửa (RFP SEC 04). Dòng cũ để hash NULL, chuỗi bắt đầu từ dòng ghi sau migration.
BEGIN;
ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS prev_hash varchar(64);
ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS hash varchar(64);
COMMIT;
