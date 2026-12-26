"""SCRUM-69: Independent backend acceptance gap tests.

Uses isolated SQLite and simulated AI.
Not a substitute for integrated demo acceptance.
"""

import copy
import io

import pytest
from docx import Document

from tests.test_ai_integration import ai_wired
from tests.test_scrum44_review import A, C, _draft
from tests.test_scrum55_admin import _admin, _login


def check(response, expected):
    assert response.status_code == expected, response.text
    return response


def history(client, mid, headers=C):
    return check(
        client.get(f"/api/v1/matters/{mid}/history", headers=headers),
        200,
    ).json()


def base(mid, hid):
    return f"/api/v1/matters/{mid}/history/{hid}"


def grant_api(client, mid, uid, admin, **flags):
    return check(
        client.put(
            f"/api/v1/admin/matters/{mid}/access/{uid}",
            headers=admin,
            json=flags or None,
        ),
        200,
    ).json()


def create_user(client, admin, uid, role):
    check(
        client.post(
            "/api/v1/admin/users",
            headers=admin,
            json={
                "user_id": uid,
                "display_name": uid,
                "roles": [role],
                "password": "qa-test-password-69",
            },
        ),
        201,
    )
    headers = _login(client, uid, "qa-test-password-69")
    assert isinstance(headers, dict)
    return headers


def test_kt18_version_content_preserved(ai_wired):
    client = ai_wired
    mid, hid = _draft(client)
    url = base(mid, hid)

    original = history(client, mid)[0]
    sections = copy.deepcopy(
        original["research_result"]["sections"]
    )

    withdrawn = check(
        client.post(f"{url}/withdraw", headers=C), 200
    ).json()

    assert withdrawn["id"] == hid
    assert withdrawn["answer_version"] == 1
    assert withdrawn["review_status"] == "draft"
    assert withdrawn["submitted_by"] is None
    assert withdrawn["submitted_at"] is None

    resubmitted = check(
        client.post(f"{url}/submit", headers=C), 200
    ).json()

    assert resubmitted["id"] == hid
    assert resubmitted["answer_version"] == 1
    assert len(history(client, mid)) == 1

    check(client.post(f"{url}/withdraw", headers=C), 200)

    sections["analysis"][0]["text"] += " QA SCRUM69 V2."

    revised = check(
        client.post(
            f"{url}/revisions",
            headers=C,
            json={"sections": sections, "note": "QA V2"},
        ),
        201,
    ).json()

    v2 = revised["id"]
    assert v2 != hid
    assert revised["answer_version"] == 2
    assert revised["previous_version_id"] == hid

    check(
        client.post(f"{base(mid, v2)}/submit", headers=C),
        200,
    )

    items = {h["id"]: h for h in history(client, mid)}

    assert set(items) == {hid, v2}
    assert items[hid]["review_status"] == "superseded"
    assert items[hid]["research_result"] == original["research_result"]
    assert items[hid]["answer"] == original["answer"]
    assert items[v2]["review_status"] == "under_review"
    assert items[v2]["research_result"]["sections"] == sections

    pending = check(
        client.get("/api/v1/reviews/pending", headers=A),
        200,
    ).json()

    assert {item["id"] for item in pending} == {v2}


def test_kt20_other_researcher_cannot_withdraw(ai_wired):
    client = ai_wired
    mid, hid = _draft(client)
    admin = _admin(client)

    other = _login(
        client, "chuyenvien", "matkhau-chuyenvien"
    )

    grant_api(client, mid, "chuyenvien", admin)

    history(client, mid, other)

    check(
        client.post(
            f"{base(mid, hid)}/withdraw",
            headers=other,
        ),
        403,
    )

    item = history(client, mid)[0]
    assert item["review_status"] == "under_review"
    assert item["submitted_by"] == "carol"


@pytest.mark.parametrize(
    "role",
    ["researcher", "reviewer", "admin", "auditor"],
)
def test_kt22_export_permissions_and_pdf_gate(ai_wired, role):
    client = ai_wired
    mid, hid = _draft(client)
    admin = _admin(client)

    uid = f"qa69-{role}"
    user = create_user(client, admin, uid, role)
    word = f"{base(mid, hid)}/export"

    check(client.get(word, headers=user), 404)

    grant_api(client, mid, uid, admin)
    history(client, mid, user)
    check(client.get(word, headers=user), 403)

    grant_api(client, mid, uid, admin, can_export=True)

    response = check(client.get(word, headers=user), 200)
    doc = Document(io.BytesIO(response.content))

    body = "\n".join(p.text for p in doc.paragraphs)
    footer = "\n".join(
        p.text
        for section in doc.sections
        for p in section.footer.paragraphs
    )

    assert "DỰ THẢO" in body
    assert "CHƯA ĐƯỢC CHUYÊN GIA PHÊ DUYỆT" in body
    assert "không gửi khách hàng" in footer.casefold()

    check(
        client.get(
            word, headers=user, params={"format": "pdf"}
        ),
        409,
    )


@pytest.mark.parametrize("role", ["admin", "auditor"])
def test_kt21_23_24_independent_export_revocation(ai_wired, role):
    client = ai_wired
    mid, hid = _draft(client)
    admin = _admin(client)

    uid = f"qa69-{role}"
    user = create_user(client, admin, uid, role)

    word = f"{base(mid, hid)}/export"
    js = f"/api/v1/matters/{mid}/export"

    grant_api(
        client, mid, uid, admin,
        can_export=True,
        can_export_json=False,
    )

    check(client.get(word, headers=user), 200)
    check(client.get(js, headers=user), 403)

    flags = grant_api(
        client, mid, uid, admin,
        can_export_json=True,
    )
    assert flags["can_export"] is True

    check(client.get(js, headers=user), 200)

    flags = grant_api(
        client, mid, uid, admin,
        can_export_json=False,
    )
    assert flags["can_export"] is True

    check(client.get(js, headers=user), 403)
    check(client.get(word, headers=user), 200)

    grant_api(
        client, mid, uid, admin,
        can_export_json=True,
    )

    flags = grant_api(
        client, mid, uid, admin,
        can_export=False,
    )

    assert flags["can_export"] is False
    assert flags["can_export_json"] is True

    check(client.get(word, headers=user), 403)
    check(client.get(js, headers=user), 200)

    items = history(client, mid, user)
    assert items[0]["id"] == hid
    assert items[0]["review_status"] == "under_review"
