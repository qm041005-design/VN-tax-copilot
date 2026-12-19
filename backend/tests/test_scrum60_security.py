
"""
SCRUM-60 - Independent security acceptance tests.

Scope:
- Word export permissions for four roles.
- Same-tenant access isolation.
- Immediate access revocation.
- Audit logging for successful exports.

Uses isolated test database and mock AI.
"""

from app.core.database import SessionLocal
from app.models import AuditLog
from tests.test_ai_integration import ai_wired
from tests.test_scrum44_review import _draft


def login(client, username, password):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": username,
            "password": password,
        },
    )
    assert response.status_code == 200, response.text
    return {
        "Authorization": f"Bearer {response.json()['access_token']}"
    }


def create_user(client, admin, username, roles):
    response = client.post(
        "/api/v1/admin/users",
        headers=admin,
        json={
            "user_id": username,
            "display_name": username,
            "roles": roles,
            "password": "scrum60-test-123",
        },
    )
    assert response.status_code == 201, response.text

    return login(client, username, "scrum60-test-123")


def grant_access(client, admin, matter_id, username):
    response = client.put(
        f"/api/v1/admin/matters/{matter_id}/access/{username}",
        headers=admin,
    )
    assert response.status_code == 200, response.text


def export_url(matter_id, history_id):
    return (
        f"/api/v1/matters/{matter_id}"
        f"/history/{history_id}/export"
    )


def assert_word(response):
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument"
    )
    assert response.content.startswith(b"PK")


def export_count(history_id):
    with SessionLocal() as db:
        return db.query(AuditLog).filter_by(
            action="history.export_docx",
            resource_id=history_id,
        ).count()


# SEC-60-01: Four-role Word export permission matrix.
def test_scrum60_word_export_four_roles(ai_wired):
    client = ai_wired
    mid, hid = _draft(client)

    admin = login(client, "quantri", "matkhau-quantri")
    researcher = login(
        client, "chuyenvien", "matkhau-chuyenvien"
    )
    reviewer = login(client, "thamdinh", "matkhau-thamdinh")
    auditor = create_user(
        client, admin, "auditor60", ["auditor"]
    )

    grant_access(client, admin, mid, "chuyenvien")
    grant_access(client, admin, mid, "thamdinh")
    grant_access(client, admin, mid, "auditor60")

    url = export_url(mid, hid)

    assert_word(client.get(url, headers=researcher))
    assert_word(client.get(url, headers=reviewer))

    assert client.get(url, headers=admin).status_code == 403
    assert client.get(url, headers=auditor).status_code == 403


# SEC-60-02: Same-tenant researcher without permission.
def test_scrum60_same_tenant_word_access_denied(ai_wired):
    client = ai_wired
    mid, hid = _draft(client)

    researcher = login(
        client, "chuyenvien", "matkhau-chuyenvien"
    )

    response = client.get(
        export_url(mid, hid),
        headers=researcher,
    )

    assert response.status_code == 404, response.text


# SEC-60-03: Access grant and immediate revocation.
def test_scrum60_word_access_grant_and_revoke(ai_wired):
    client = ai_wired
    mid, hid = _draft(client)

    admin = login(client, "quantri", "matkhau-quantri")
    researcher = login(
        client, "chuyenvien", "matkhau-chuyenvien"
    )

    url = export_url(mid, hid)

    assert client.get(
        url, headers=researcher
    ).status_code == 404

    grant_access(client, admin, mid, "chuyenvien")

    assert_word(client.get(url, headers=researcher))

    response = client.delete(
        f"/api/v1/admin/matters/{mid}/access/chuyenvien",
        headers=admin,
    )
    assert response.status_code == 204, response.text

    # Existing login token must lose matter access immediately.
    assert client.get(
        url, headers=researcher
    ).status_code == 404

    assert client.get(
        "/api/v1/me", headers=researcher
    ).status_code == 200


# SEC-60-04: Reviewer without assignment cannot export.
def test_scrum60_unassigned_reviewer_cannot_export(ai_wired):
    client = ai_wired
    mid, hid = _draft(client)

    admin = login(client, "quantri", "matkhau-quantri")
    reviewer = login(client, "thamdinh", "matkhau-thamdinh")

    url = export_url(mid, hid)

    assert client.get(
        url, headers=reviewer
    ).status_code == 404

    grant_access(client, admin, mid, "thamdinh")

    assert_word(client.get(url, headers=reviewer))

    response = client.delete(
        f"/api/v1/admin/matters/{mid}/access/thamdinh",
        headers=admin,
    )
    assert response.status_code == 204, response.text

    assert client.get(
        url, headers=reviewer
    ).status_code == 404


# SEC-60-05: Successful and denied export audit records.
def test_scrum60_word_export_audit(ai_wired):
    client = ai_wired
    mid, hid = _draft(client)

    admin = login(client, "quantri", "matkhau-quantri")
    researcher = login(
        client, "chuyenvien", "matkhau-chuyenvien"
    )
    auditor = create_user(
        client, admin, "auditor60", ["auditor"]
    )

    grant_access(client, admin, mid, "auditor60")

    url = export_url(mid, hid)
    before = export_count(hid)

    assert client.get(url).status_code == 401
    assert client.get(url, headers=admin).status_code == 403
    assert client.get(url, headers=auditor).status_code == 403
    assert client.get(url, headers=researcher).status_code == 404

    assert export_count(hid) == before

    grant_access(client, admin, mid, "chuyenvien")
    assert_word(client.get(url, headers=researcher))

    assert export_count(hid) == before + 1

    with SessionLocal() as db:
        logs = db.query(AuditLog).filter_by(
            action="history.export_docx",
            resource_id=hid,
            actor="chuyenvien",
        ).all()

        assert len(logs) == 1
