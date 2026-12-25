"""Băm mật khẩu cho một tài khoản demo trong AUTH_USERS (SCRUM-55). Mật khẩu gõ ẩn, không lưu ở đâu.

Chạy trong thư mục backend:  python -m scripts.hash_password
Rồi khai:  AUTH_USERS=<tên>:<tenant>:<vai trò>:<chuỗi in ra>   (nhiều tài khoản ngăn cách dấu phẩy)
"""
from getpass import getpass

from app.core.security import hash_password

if __name__ == "__main__":
    password = getpass("Mật khẩu mới: ")
    if len(password) < 8 or password != getpass("Nhập lại: "):
        raise SystemExit("Mật khẩu phải từ 8 ký tự và hai lần nhập phải giống nhau")
    print(hash_password(password))
