"""RFP DAT 05: xóa hẳn hồ sơ đã lưu trữ quá hạn lưu (mặc định 24 tháng), bỏ qua hồ sơ đang giữ theo yêu cầu pháp lý.

Chạy trong thư mục backend:
    python -m scripts.apply_retention            # chỉ liệt kê, không xóa
    python -m scripts.apply_retention --apply    # xóa thật, mỗi hồ sơ một dòng matter.purge trong nhật ký
shortcut: nhật ký kiểm toán chưa tự xóa sau 12 tháng vì đang nối chuỗi hash; muốn xóa cần lưu mốc hash trước đã.
"""
import argparse
from datetime import timedelta

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import CurrentUser
from app.models import Matter, MatterStatus
from app.models.base_mixins import utcnow
from app.services.admin_service import purge_matter


def expired(db, months: int) -> list[Matter]:
    cutoff = utcnow() - timedelta(days=30 * months)
    return list(db.scalars(select(Matter).where(Matter.status == MatterStatus.ARCHIVED.value,
                                                Matter.legal_hold.is_(False), Matter.updated_at < cutoff)))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--months", type=int, default=24)
    parser.add_argument("--apply", action="store_true", help="xóa thật (mặc định chỉ liệt kê)")
    args = parser.parse_args(argv)
    with SessionLocal() as db:
        rows = expired(db, args.months)
        for m in rows:
            print(f"{'XOA' if args.apply else 'SE XOA'} {m.id} (lưu trữ từ {m.updated_at:%d/%m/%Y})")
            if args.apply:
                purge_matter(db, CurrentUser("system-retention", m.tenant_id, ("admin",)), m)
        print(f"{len(rows)} hồ sơ quá {args.months} tháng" + ("" if args.apply else " – chạy lại với --apply để xóa"))
    return len(rows)


if __name__ == "__main__":
    main()
