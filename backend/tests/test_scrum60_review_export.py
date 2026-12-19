
"""SCRUM-60: Additional acceptance tests for KT18, KT19 and KT22."""

import io
import unicodedata

import pytest
from docx import Document

from app.core.database import SessionLocal
from app.models import AuditLog
from tests.test_scrum44_review import A, C, _draft
from tests.test_scrum55_auth_review import _sections
from tests.test_ai_integration import ai_wired  # noqa: F401


def _base(mid, hid):
    return f"/api/v1/matters/{mid}/history/{hid}"


def _export_count(hid):
    with SessionLocal() as db:
        return db.query(AuditLog).filter_by(
            action="history.export_docx",
            resource_id=hid,
        ).count()


def _normalize(text):
    return " ".join(
        unicodedata.normalize("NFC", text).casefold().split()
    )


def test_kt18_resubmit_same_version(ai_wired):
    """Withdraw V1 and resubmit without creating another version."""
    client = ai_wired
    mid, hid = _draft(client)
    base = _base(mid, hid)

    sections, _ = _sections(client, mid, hid)

    locked = client.post(
        f"{base}/revisions",
        headers=C,
        json={"sections": sections, "note": "Test locked version"},
    )
    assert locked.status_code == 409, locked.text

    before = client.get(
        f"/api/v1/matters/{mid}/history", headers=C
    )
    assert before.status_code == 200

    withdrawn = client.post(f"{base}/withdraw", headers=C)
    assert withdrawn.status_code == 200, withdrawn.text
    assert withdrawn.json()["id"] == hid
    assert withdrawn.json()["review_status"] == "draft"
    assert withdrawn.json()["submitted_by"] is None

    resubmitted = client.post(f"{base}/submit", headers=C)
    assert resubmitted.status_code == 200, resubmitted.text
    assert resubmitted.json()["id"] == hid
    assert resubmitted.json()["review_status"] == "under_review"

    after = client.get(
        f"/api/v1/matters/{mid}/history", headers=C
    )
    assert after.status_code == 200
    assert len(after.json()) == len(before.json())

    withdrawn_again = client.post(
        f"{base}/withdraw", headers=C
    )
    assert withdrawn_again.status_code == 200

    revised = client.post(
        f"{base}/revisions",
        headers=C,
        json={"sections": sections, "note": "Cap nhat V2"},
    )
    assert revised.status_code == 201, revised.text

    v2 = revised.json()
    assert v2["id"] != hid
    assert v2["previous_version_id"] == hid
    assert v2["answer_version"] == withdrawn.json()["answer_version"] + 1

    submitted = client.post(
        f"{_base(mid, v2['id'])}/submit", headers=C
    )
    assert submitted.status_code == 200
    assert submitted.json()["review_status"] == "under_review"

    pending = client.get(
        "/api/v1/reviews/pending", headers=A
    )
    assert pending.status_code == 200
    assert v2["id"] in pending.text
    assert hid not in pending.text

    with SessionLocal() as db:
        count = db.query(AuditLog).filter_by(
            action="history.withdraw",
            resource_id=hid,
        ).count()
        assert count == 2


def test_kt19_cannot_approve_obsolete_version(ai_wired):
    """Withdrawn and superseded versions cannot be approved."""
    client = ai_wired
    mid, hid = _draft(client)
    base = _base(mid, hid)

    withdrawn = client.post(f"{base}/withdraw", headers=C)
    assert withdrawn.status_code == 200

    decision = {"decision": "approved"}

    blocked = client.post(
        f"{base}/review", headers=A, json=decision
    )
    assert blocked.status_code == 409, blocked.text

    sections, _ = _sections(client, mid, hid)

    revised = client.post(
        f"{base}/revisions",
        headers=C,
        json={"sections": sections, "note": "Tao V2"},
    )
    assert revised.status_code == 201, revised.text

    v2id = revised.json()["id"]
    v2base = _base(mid, v2id)

    assert client.post(
        f"{v2base}/submit", headers=C
    ).status_code == 200

    obsolete = client.post(
        f"{base}/review", headers=A, json=decision
    )
    assert obsolete.status_code == 409, obsolete.text

    approved = client.post(
        f"{v2base}/review", headers=A, json=decision
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["review_status"] == "approved"

    assert client.post(
        f"{v2base}/withdraw", headers=C
    ).status_code == 409

    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(
            action="history.review",
            resource_id=hid,
        ).count() == 0

        assert db.query(AuditLog).filter_by(
            action="history.review",
            resource_id=v2id,
        ).count() == 1


@pytest.mark.parametrize(
    "state, expected_label",
    [
        ("draft", "DỰ THẢO"),
        ("under_review", "DỰ THẢO"),
        ("rejected", "CHUYÊN GIA ĐÃ TỪ CHỐI"),
    ],
)
def test_kt22_internal_word_warning(
    ai_wired, state, expected_label
):
    """Unapproved Word files require a status label and warning."""
    client = ai_wired
    mid, hid = _draft(client, submit=(state != "draft"))
    base = _base(mid, hid)

    if state == "rejected":
        rejected = client.post(
            f"{base}/review",
            headers=A,
            json={
                "decision": "rejected",
                "note": "Can bo sung can cu",
            },
        )
        assert rejected.status_code == 200

    before = _export_count(hid)

    response = client.get(f"{base}/export", headers=C)
    assert response.status_code == 200, response.text

    assert _export_count(hid) == before + 1

    doc = Document(io.BytesIO(response.content))

    body = "\n".join(p.text for p in doc.paragraphs)
    footer = "\n".join(
        p.text
        for section in doc.sections
        for p in section.footer.paragraphs
    )

    assert _normalize(expected_label) in _normalize(body), body

    normalized_footer = _normalize(footer)

    assert "khách hàng" in normalized_footer, (
        f"KT22 {state}: missing customer warning. "
        f"Actual footer: {footer!r}"
    )

    assert (
        "không gửi" in normalized_footer
        or "không được gửi" in normalized_footer
        or "không sử dụng để gửi" in normalized_footer
        or "không dùng để gửi" in normalized_footer
    ), (
        f"KT22 {state}: missing prohibition warning. "
        f"Actual footer: {footer!r}"
    )


def test_kt22_approved_word_label(ai_wired):
    """Approved Word must display its approved status."""
    client = ai_wired
    mid, hid = _draft(client)
    base = _base(mid, hid)

    approved = client.post(
        f"{base}/review",
        headers=A,
        json={"decision": "approved"},
    )
    assert approved.status_code == 200

    before = _export_count(hid)

    response = client.get(f"{base}/export", headers=C)
    assert response.status_code == 200
    assert _export_count(hid) == before + 1

    doc = Document(io.BytesIO(response.content))
    body = "\n".join(p.text for p in doc.paragraphs)

    assert "ĐÃ ĐƯỢC CHUYÊN GIA PHÊ DUYỆT" in body
    assert "CHƯA ĐƯỢC CHUYÊN GIA PHÊ DUYỆT" not in body
