"""
tests/conftest.py  –  THIẾT LẬP CHUNG CHO PYTEST
=================================================
File đặc biệt: pytest tự nạp trước khi chạy test.

- Ép các biến môi trường NGAY ĐẦU FILE, trước khi import app (cấu hình được đọc lúc import):
    DATABASE_URL -> SQLite file (test.db) để test không đụng tới PostgreSQL thật
                    (chạy được cả trên GitHub Actions không có DB).
    CORS_ORIGINS -> cố định để test CORS cho kết quả giống nhau trên mọi máy.
- Fixture `client`: trước MỖI test, xóa và tạo lại toàn bộ bảng -> các test độc lập nhau.
"""
import os

# Mặc định SQLite. Test trên PostgreSQL thật: đặt TEST_DATABASE_URL tới một DB RIÊNG cho test
# (fixture xóa sạch bảng mỗi test – KHÔNG trỏ vào DB dev/prod). Xem README mục "Test trên PostgreSQL".
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or "sqlite:///./test.db"  # TRƯỚC khi import app
os.environ["APP_ENV"] = "dev"
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
# Token khớp tests/helpers.py: token của <user> là "test-token-<user>-local"
# alice = chuyên viên + thẩm định, bob = researcher ở tenant khác, carol = researcher, dave = auditor (chỉ xem)
os.environ["AUTH_TOKENS"] = ("test-token-alice-local:alice:thtax:researcher+reviewer,test-token-bob-local:bob:other,"
                             "test-token-carol-local:carol:thtax:researcher,test-token-dave-local:dave:thtax:auditor")
# Tài khoản đăng nhập (SCRUM-55): mật khẩu test "matkhau-<tên>"; băm sẵn bằng pbkdf2 giống scripts/hash_password.py
import hashlib  # noqa: E402


def _hashed(password: str) -> str:
    salt = b"salt-co-dinh-test"
    return f"pbkdf2_sha256.100000.{salt.hex()}.{hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100_000).hex()}"


os.environ["AUTH_USERS"] = (f"chuyenvien:thtax:researcher:{_hashed('matkhau-chuyenvien')},"
                            f"thamdinh:thtax:reviewer:{_hashed('matkhau-thamdinh')},"
                            f"quantri:thtax:admin:{_hashed('matkhau-quantri')}")
os.environ["AUTH_SECRET"] = "khoa-ky-token-chi-dung-cho-test-0123456789"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import MetaData

from app.core.database import Base, engine
from app.main import app


def _drop_every_table():
    # Xóa MỌI bảng đang có trong DB test (kể cả bảng do nhánh khác / nhóm khác tạo, vd legal_document_amendments),
    # không chỉ bảng backend biết -> chuyển nhánh không làm test lỗi vì khóa ngoại. Vì vậy DB test phải dùng riêng.
    existing = MetaData()
    existing.reflect(bind=engine)
    existing.drop_all(bind=engine)


@pytest.fixture()
def client():
    _drop_every_table()
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:  # TestClient giả lập trình duyệt gọi API, không cần mở cổng thật
        yield c
    # Dọn cả SAU test: không để dữ liệu mẫu (vd văn bản 48/2024/QH15) lại cho bước sau dùng chung DB
    # (CI chạy smoke_public_source.py ngay sau pytest trên cùng DB, gặp mã trùng sẽ dừng).
    _drop_every_table()
