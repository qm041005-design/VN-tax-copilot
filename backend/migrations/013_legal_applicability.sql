-- 013: ngoại lệ "áp dụng từ kỳ tính thuế năm X" sớm hơn ngày hiệu lực chung (vd khoản 2 Điều 29 Luật 109/2025/QH15).
-- Backend tự tạo bảng khi khởi động; file này cho DB nâng cấp bằng tay. Chạy lại nhiều lần vẫn an toàn.
BEGIN;
CREATE TABLE IF NOT EXISTS legal_applicability (
    id serial PRIMARY KEY,
    doc_id integer NOT NULL REFERENCES legal_documents(id),
    scope text NOT NULL,
    first_tax_year integer NOT NULL,
    source_provision varchar(200) NOT NULL,
    source_url varchar(1000)
);
CREATE INDEX IF NOT EXISTS ix_legal_applicability_doc_id ON legal_applicability (doc_id);
COMMIT;
