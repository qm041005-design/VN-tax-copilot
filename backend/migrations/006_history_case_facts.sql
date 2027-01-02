-- PostgreSQL only. Chạy SAU 005_tax_types_and_chunk_expiry.sql. Chạy lại nhiều lần vẫn an toàn.
-- Lưu dữ kiện bổ sung có cấu trúc của lượt tra cứu (hỏi làm rõ) để frontend gửi tiếp.
-- Không xóa dữ liệu: lượt tra cứu cũ để NULL.
BEGIN;
ALTER TABLE research_history ADD COLUMN IF NOT EXISTS clarification_scenario varchar(32);
ALTER TABLE research_history ADD COLUMN IF NOT EXISTS case_facts json;
COMMIT;
