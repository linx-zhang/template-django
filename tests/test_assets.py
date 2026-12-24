from urllib.request import Request, urlopen

import pytest
from django.test import Client

from apps.accounts.models import User

pytestmark = pytest.mark.django_db


def login(client: Client, username: str, password: str) -> None:
    csrf = client.get("/api/v1/auth/csrf")
    assert csrf.status_code == 200
    token = csrf.json()["csrf_token"]
    response = client.post(
        "/api/v1/auth/login",
        data={"username": username, "password": password},
        content_type="application/json",
        headers={"X-CSRFToken": token},
    )
    assert response.status_code == 200


def test_assets_require_authentication(client):
    response = client.get("/api/v1/assets/usage")
    assert response.status_code == 401
    assert response.json()["code"] == "unauthenticated"
    assert response.json()["request_id"]


def test_presigned_upload_updates_usage(client):
    User.objects.create_user("linx", password="correct-horse")
    login(client, "linx", "correct-horse")
    body = b"hello storage"
    token = client.cookies["csrftoken"].value
    created = client.post(
        "/api/v1/assets",
        data={"filename": "hello.txt", "content_type": "text/plain", "size": len(body)},
        content_type="application/json",
        headers={"X-CSRFToken": token},
    )
    assert created.status_code == 201
    plan = created.json()
    upload = Request(plan["upload_url"], data=body, headers=plan["headers"], method="PUT")
    with urlopen(upload, timeout=10) as uploaded:
        assert uploaded.status in {200, 204}

    completed = client.post(
        f"/api/v1/assets/{plan['asset']['id']}/complete",
        headers={"X-CSRFToken": token},
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "uploaded"

    usage = client.get("/api/v1/assets/usage")
    assert usage.json()["used_bytes"] >= len(body)

    download = client.get(f"/api/v1/assets/{plan['asset']['id']}/download-url")
    with urlopen(download.json()["url"], timeout=10) as fetched:
        assert fetched.read() == body

    deleted = client.delete(
        f"/api/v1/assets/{plan['asset']['id']}",
        headers={"X-CSRFToken": token},
    )
    assert deleted.status_code == 204
    assert client.get("/api/v1/assets/usage").json()["used_bytes"] == 0


def test_quota_rejects_oversized_reservation(client):
    user = User.objects.create_user("linx", password="correct-horse")
    user.storage_quota_bytes = 4
    user.save(update_fields=["storage_quota_bytes"])
    login(client, "linx", "correct-horse")
    token = client.cookies["csrftoken"].value
    rejected = client.post(
        "/api/v1/assets",
        data={"filename": "big.txt", "content_type": "text/plain", "size": 5},
        content_type="application/json",
        headers={"X-CSRFToken": token},
    )
    assert rejected.status_code == 409
    assert rejected.json()["code"] == "conflict"


def test_schema_documents_api(client):
    response = client.get("/api/v1/schema")
    assert response.status_code == 200
    assert b"/api/v1/assets" in response.content


def test_cors_allows_configured_origin(client):
    allowed = client.options(
        "/api/v1/assets",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://127.0.0.1:5173"
