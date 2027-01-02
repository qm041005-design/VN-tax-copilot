"""
app/models/audit.py  –  BẢNG NHẬT KÝ KIỂM TOÁN (audit_logs)
===========================================================
Mục đích:
    Ghi lại "AI đã làm GÌ, LÚC NÀO, với ĐỐI TƯỢNG NÀO". RFP yêu cầu (SEC 04, DAT 04):
    log truy cập/thay đổi, thời gian UTC, có mã định danh ổn định.

Mỗi lần tạo / sửa / archive hồ sơ hoặc lưu lịch sử tra cứu, service sẽ thêm 1 dòng vào đây.
Bảng này CHỈ THÊM, không sửa/xóa (nguyên tắc audit log).
Chống sửa (RFP SEC 04 "tamper evident"): mỗi dòng có hash = SHA-256(hash dòng trước + nội dung dòng),
nối thành chuỗi theo từng tổ chức. Sửa hay xóa một dòng giữa chuỗi -> GET /audit/verify báo đứt ở dòng đó.
shortcut: thứ tự chuỗi theo created_at nên chỉ đúng khi một backend ghi log; chạy nhiều máy thì cần cột số thứ tự.
"""
import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import JSON, DateTime, String, Uuid, event, select, text
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.database import Base
from app.models.base_mixins import utcnow


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True)
    actor: Mapped[str] = mapped_column(String(64))            # user_id người thực hiện
    action: Mapped[str] = mapped_column(String(64))           # vd: matter.create, matter.update, history.create
    resource_type: Mapped[str] = mapped_column(String(32))    # loại đối tượng: matter | research_history
    resource_id: Mapped[str] = mapped_column(String(64))      # ID đối tượng bị tác động
    detail: Mapped[dict] = mapped_column(JSON, default=dict)  # thông tin thêm (vd các trường đã sửa)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    prev_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)  # hash dòng trước cùng tổ chức
    hash: Mapped[str | None] = mapped_column(String(64), nullable=True)       # dòng cũ trước migration 009: None


def _naive_utc(ts: datetime) -> datetime:
    return ts.astimezone(timezone.utc).replace(tzinfo=None) if ts.tzinfo else ts  # SQLite trả giờ không kèm múi


def audit_digest(row: AuditLog, prev_hash: str | None) -> str:
    """Hash của một dòng: đổi bất kỳ trường nào (kể cả thời gian, chi tiết) thì hash đổi."""
    ts = _naive_utc(row.created_at)
    payload = json.dumps([prev_hash or "", row.tenant_id, row.actor, row.action, row.resource_type, row.resource_id,
                          row.detail or {}, ts.isoformat(timespec="microseconds")],
                         sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()


def _last(session: Session, tenant_id: str) -> tuple[str | None, datetime | None]:
    row = session.execute(select(AuditLog.hash, AuditLog.created_at)
                          .where(AuditLog.tenant_id == tenant_id, AuditLog.hash.is_not(None))
                          .order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(1)).first()
    return (row[0], _naive_utc(row[1])) if row else (None, None)


@event.listens_for(Session, "before_flush")
def _chain_new_audit_rows(session: Session, _ctx, _instances) -> None:
    """Gắn hash cho mọi dòng audit mới ngay trước khi ghi xuống DB, dù dòng được thêm từ đâu."""
    rows = [o for o in session.new if isinstance(o, AuditLog) and o.hash is None]
    if not rows:
        return
    last: dict[str, tuple[str | None, datetime | None]] = {}
    with session.no_autoflush:
        for row in rows:
            if row.tenant_id not in last:
                if session.get_bind().dialect.name == "postgresql":  # 2 request cùng lúc không rẽ đôi chuỗi
                    session.execute(text("SELECT pg_advisory_xact_lock(hashtext(:t))"), {"t": row.tenant_id})
                last[row.tenant_id] = _last(session, row.tenant_id)
            prev_hash, prev_ts = last[row.tenant_id]
            ts = _naive_utc(row.created_at or utcnow())
            if prev_ts is not None and ts <= prev_ts:  # đồng hồ Windows thô: ép thời gian tăng dần để thứ tự chuỗi rõ ràng
                ts = prev_ts + timedelta(microseconds=1)
            row.created_at = ts.replace(tzinfo=timezone.utc)
            row.prev_hash = prev_hash
            row.hash = audit_digest(row, prev_hash)
            last[row.tenant_id] = (row.hash, ts)
