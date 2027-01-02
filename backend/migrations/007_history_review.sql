-- PostgreSQL only. Chạy SAU 006_history_case_facts.sql. Chạy lại nhiều lần vẫn an toàn.
-- Chuyên gia phê duyệt / từ chối bản nháp (RFP RES 08, Figure 3). Lượt tra cứu cũ để NULL.
BEGIN;
ALTER TABLE research_history ADD COLUMN IF NOT EXISTS reviewed_by varchar(64);
ALTER TABLE research_history ADD COLUMN IF NOT EXISTS reviewed_at timestamptz;
ALTER TABLE research_history ADD COLUMN IF NOT EXISTS review_note text;
COMMIT;
