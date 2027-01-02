"""
tests/helpers.py  –  HÀM DÙNG CHUNG CHO CÁC FILE TEST
=====================================================
auth(user, tenant) trả header Authorization: Bearer <token> của user đó (token khai trong conftest.py).
tenant chỉ để test dễ đọc; tenant thật lấy từ token phía server.
"""


def auth(user_id: str, tenant_id: str) -> dict:
    return {"Authorization": f"Bearer test-token-{user_id}-local"}


def grant(matter_id: str, user_id: str, tenant_id: str = "thtax", **flags) -> None:
    """Cấp quyền hồ sơ thẳng vào DB cho dữ liệu test (API cấp quyền thật được test ở test_scrum55_admin.py)."""
    import uuid

    from app.core.database import SessionLocal
    from app.models import MatterAccess
    with SessionLocal() as db:
        db.add(MatterAccess(matter_id=uuid.UUID(matter_id), user_id=user_id, tenant_id=tenant_id, granted_by="test",
                            **flags))  # flags: can_export=True, can_export_json=True
        db.commit()
