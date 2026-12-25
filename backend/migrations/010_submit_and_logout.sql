-- 010: gửi thẩm định (người gửi, thời điểm) và đăng xuất (token_version). Chạy lại nhiều lần vẫn an toàn.
BEGIN;
ALTER TABLE research_history ADD COLUMN IF NOT EXISTS submitted_by varchar(64);
ALTER TABLE research_history ADD COLUMN IF NOT EXISTS submitted_at timestamp with time zone;
ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS token_version integer NOT NULL DEFAULT 0;
COMMIT;
