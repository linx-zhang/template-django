import httpx
import pytest

from apps.core.http import OutboundHttp, OutboundTimeout, OutboundUnavailable


def test_outbound_http_returns_response():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["user-agent"] == "template-django"
        return httpx.Response(200, json={"ok": True})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    http = OutboundHttp(client=client)
    try:
        response = http.get("https://example.test/health")
    finally:
        client.close()
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_outbound_http_maps_timeout():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    http = OutboundHttp(client=client)
    try:
        with pytest.raises(OutboundTimeout):
            http.get("https://example.test/slow")
    finally:
        client.close()


def test_outbound_http_maps_connection_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    http = OutboundHttp(client=client)
    try:
        with pytest.raises(OutboundUnavailable):
            http.post("https://example.test/ocr")
    finally:
        client.close()
