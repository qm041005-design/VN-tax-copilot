-- 012: SSO Keycloak (SCRUM-61): thời điểm đăng xuất, token SSO cấp trước đó bị từ chối.
--      KT09: danh sách người nhận được phép của hồ sơ. DAT 05: cờ giữ theo yêu cầu pháp lý.
--      RFP DAT 03: nguồn gốc mỗi lượt tra cứu (request_id, phiên bản prompt / model / chính sách, phiên bản nguồn).
-- Lượt cũ có provenance = NULL. Chạy lại nhiều lần vẫn an toàn.
BEGIN;
ALTER TABLE IF EXISTS users ADD COLUMN IF NOT EXISTS logged_out_at timestamp with time zone;
ALTER TABLE research_history ADD COLUMN IF NOT EXISTS provenance json;
-- KT09: người nhận được phép gửi báo cáo đã duyệt ra ngoài; hồ sơ cũ = danh sách rỗng (chỉ tải về nội bộ)
ALTER TABLE matters ADD COLUMN IF NOT EXISTS allowed_recipients json NOT NULL DEFAULT '[]';
-- DAT 05: hồ sơ đang giữ theo yêu cầu pháp lý thì không được xóa hẳn
ALTER TABLE matters ADD COLUMN IF NOT EXISTS legal_hold boolean NOT NULL DEFAULT false;
COMMIT;
