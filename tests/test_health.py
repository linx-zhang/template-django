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


@pytest.mark.django_db
def test_ready_checks_cache(client, monkeypatch):
    from django.core.cache import cache
    from redis.exceptions import ConnectionError as RedisConnectionError

    def unavailable(*args, **kwargs):
        raise RedisConnectionError

    monkeypatch.setattr(cache, "set", unavailable)
    assert client.get("/health/ready").status_code == 503


@pytest.mark.django_db
def test_ready_checks_storage(client, monkeypatch):
    def unavailable():
        raise OSError

    monkeypatch.setattr("config.health.bucket_ready", unavailable)
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 503
