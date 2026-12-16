-- PostgreSQL only. Chạy SAU 007_history_review.sql. Chạy lại nhiều lần vẫn an toàn.
-- Phiên bản báo cáo (SCRUM-55): sửa bản nháp tạo dòng mới trỏ về bản trước; bản cũ chuyển superseded.
BEGIN;
ALTER TABLE research_history ADD COLUMN IF NOT EXISTS previous_version_id uuid
    REFERENCES research_history(id) ON DELETE SET NULL;
ALTER TABLE research_history ADD COLUMN IF NOT EXISTS revision_note text;
COMMIT;
