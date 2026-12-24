import pytest
from django.db import OperationalError, connection


def test_live_needs_no_database(client):
    assert client.get("/health/live").status_code == 200


@pytest.mark.django_db
def test_ready_checks_database(client, monkeypatch):
    assert client.get("/health/ready").status_code == 200

    def unavailable():
        raise OperationalError

    monkeypatch.setattr(connection, "cursor", unavailable)
    assert client.get("/health/ready").status_code == 503
