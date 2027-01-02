"""
app/core/config.py  –  CẤU HÌNH TẬP TRUNG CỦA ỨNG DỤNG
=========================================================
Mục đích:
    Gom mọi thiết lập (địa chỉ database, tên app, môi trường chạy...) vào MỘT chỗ.
    Các file khác chỉ cần `from app.core.config import settings` rồi dùng
    `settings.database_url`, không tự đọc biến môi trường rải rác.

Cách giá trị được nạp (ưu tiên từ cao xuống thấp):
    1. Biến môi trường của hệ điều hành / docker-compose (vd: DATABASE_URL=...)
    2. File `.env` đặt cạnh thư mục backend (copy từ `.env.example`)
    3. Giá trị mặc định ghi ngay trong class bên dưới

Lưu ý bảo mật:
    KHÔNG ghi mật khẩu thật vào code hay commit file `.env` (đã nằm trong .gitignore).
    Mặc định bên dưới chỉ là mật khẩu dev trùng với docker-compose.yml.
"""
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


ROLES = ("researcher", "reviewer", "admin", "auditor")

class Settings(BaseSettings):
    # Thông tin hiển thị trên trang Swagger (/docs)
    app_name: str = "VN Tax Research Copilot API"
    app_version: str = "0.1.0"

    # "dev" | "staging" | "prod" – dùng để bật/tắt tính năng theo môi trường sau này
    app_env: str = "dev"

    # Chuỗi kết nối PostgreSQL, định dạng:
    #   postgresql://<user>:<password>@<host>:<port>/<tên_db>
    # - Chạy local (backend trên máy, DB trong docker): host = localhost
    # - Chạy trong docker-compose: host = db (tên service), đã set sẵn trong docker-compose.yml
    database_url: str = "postgresql://vntax_admin:vntax_secret@localhost:5432/vntax_copilot"

    # --- CORS ---
    # Các origin của frontend được phép gọi trực tiếp backend từ trình duyệt, ngăn cách bằng dấu phẩy.
    # Ví dụ prod:  CORS_ORIGINS=https://copilot.example.com
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # --- Xác thực tối thiểu (môi trường thử nghiệm) ---
    # Danh sách token cố định, mỗi mục dạng  <token>:<user_id>:<tenant_id>[:<vai trò>], ngăn cách bằng dấu phẩy.
    #   AUTH_TOKENS=tok-alice-xxxx:alice:thtax:reviewer,tok-bob-yyyy:bob:other
    # Vai trò (RFP SEC 01): researcher (mặc định) | reviewer | admin | auditor (chỉ xem).
    # Rỗng = không ai gọi được API (an toàn mặc định). Token phải >= 16 ký tự.
    auth_tokens: str = ""

    # --- Đăng nhập tài khoản demo (SCRUM-55) ---
    # Mỗi mục  <tên đăng nhập>:<tenant_id>:<vai trò>:<mật khẩu đã băm>, ngăn cách bằng dấu phẩy.
    #   Băm mật khẩu (không lưu mật khẩu gốc):  python -m scripts.hash_password
    # AUTH_SECRET: chuỗi ngẫu nhiên >= 32 ký tự để ký token đăng nhập; đổi chuỗi này = mọi phiên đang mở hết hiệu lực.
    auth_users: str = ""
    auth_secret: str = ""
    auth_token_minutes: int = 480  # token hết hạn sau 8 giờ, phải đăng nhập lại
    # SSO + MFA qua Keycloak (SCRUM-61 của Phúc). Bỏ trống OIDC_ISSUER = tắt SSO, chỉ dùng đăng nhập mật khẩu.
    #   OIDC_ISSUER   : issuer đúng như trong token, vd http://localhost:8080/realms/thtax
    #   OIDC_AUDIENCE : token phải có audience này (Keycloak thêm bằng audience mapper)
    #   OIDC_JWKS_URL : nơi lấy khóa công khai; trống = <issuer>/protocol/openid-connect/certs.
    #                   Backend chạy trong Docker cùng Keycloak thì đặt http://keycloak:8080/realms/thtax/protocol/openid-connect/certs
    oidc_issuer: str = ""
    oidc_audience: str = "vntax-backend"
    oidc_jwks_url: str = ""

    # --- Nối AI cho /research (prompt tuần 4 của Quân + guardrails của An) ---
    # Đường dẫn "module:hàm" do nhóm AI cung cấp, chỉ cấu hình ở server. Bỏ trống = không gọi model (an toàn mặc định).
    #   RESEARCH_ASSESSOR  : assess(SafeResearchInput) -> list[EvidenceAssessment]   (bộ đánh giá căn cứ của An)
    #   RESEARCH_COMPLETION: complete(messages) -> JSON text | dict                 (hàm gọi model; key/model tự đọc env)
    research_assessor: str = ""
    research_completion: str = ""
    research_ai_enabled: str = ""  # cùng biến RESEARCH_AI_ENABLED của provider: chỉ "true" mới gọi model
    # KT09 / Q11: kênh xuất báo cáo được phép. "tai_ve" = tải về đọc nội bộ (bản nháp có dấu DỰ THẢO);
    # kênh khác (vd email) = gửi ra ngoài: chỉ bản đã duyệt, người nhận phải có trong allowed_recipients của hồ sơ.
    export_channels: str = "tai_ve,email"
    research_quota_per_hour: int = 60  # RFP OPS 01 / ARC 03: số lượt /research tối đa mỗi người mỗi giờ; 0 = không giới hạn
    research_ai_model: str = ""  # cùng biến RESEARCH_AI_MODEL của provider, chỉ để ghi vào lịch sử (DAT 03)

    # env_file: đọc file .env; extra="ignore": bỏ qua biến lạ để không báo lỗi
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        """Chuỗi CORS_ORIGINS -> danh sách origin (bỏ khoảng trắng, bỏ phần tử rỗng)."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ai_enabled(self) -> bool:
        return bool(self.research_assessor and self.research_completion) and self.research_ai_enabled.lower() == "true"

    @model_validator(mode="after")
    def _no_model_when_off(self):
        """AI tắt thì không có model nào trả lời -> lịch sử (DAT 03) không được ghi tên model."""
        if not self.ai_enabled:
            self.research_ai_model = ""
        return self

    @property
    def auth_token_map(self) -> dict[str, tuple[str, str, str]]:
        """AUTH_TOKENS -> {token: (user_id, tenant_id, vai trò)}; nhiều vai trò nối bằng '+', vd researcher+reviewer.
        Sai định dạng / token ngắn / vai trò lạ -> lỗi khi khởi động."""
        result = {}
        for item in filter(None, (i.strip() for i in self.auth_tokens.split(","))):
            parts = [p.strip() for p in item.split(":")]
            if len(parts) == 3:
                parts.append("researcher")
            if len(parts) != 4 or not all(parts) or len(parts[0]) < 16 or not set(parts[3].split("+")) <= set(ROLES):
                raise ValueError(f"AUTH_TOKENS sai định dạng ở mục bắt đầu bằng '{item[:4]}…'")
            result[parts[0]] = (parts[1], parts[2], parts[3])
        return result

    @property
    def auth_user_map(self) -> dict[str, tuple[str, str, str]]:
        """AUTH_USERS -> {tên đăng nhập: (tenant_id, role, mật khẩu đã băm)}. Sai định dạng / thiếu AUTH_SECRET -> lỗi khi khởi động."""
        result = {}
        for item in filter(None, (i.strip() for i in self.auth_users.split(","))):
            parts = [p.strip() for p in item.split(":")]
            hashed = parts[3].split(".") if len(parts) == 4 else []
            if (len(parts) != 4 or not all(parts) or not set(parts[2].split("+")) <= set(ROLES) or len(hashed) != 4
                    or hashed[0] != "pbkdf2_sha256" or not hashed[1].isdigit() or int(hashed[1]) < 100_000
                    or not all(len(h) >= 32 and set(h) <= set("0123456789abcdef") for h in hashed[2:])):
                raise ValueError(f"AUTH_USERS sai định dạng ở mục bắt đầu bằng '{item[:4]}…'")
            result[parts[0]] = (parts[1], parts[2], parts[3])
        if result and len(self.auth_secret) < 32:
            raise ValueError("Có AUTH_USERS thì AUTH_SECRET phải dài ít nhất 32 ký tự")
        return result


# Tạo 1 đối tượng dùng chung toàn app (singleton đơn giản)
settings = Settings()
