import atexit
import threading

import httpx
from django.conf import settings

USER_AGENT = "template-django"
_lock = threading.Lock()
_shared: "OutboundHttp | None" = None


class OutboundError(Exception):
    """Base error for calls this application makes to another HTTP service."""


class OutboundTimeout(OutboundError):
    pass


class OutboundUnavailable(OutboundError):
    pass


class OutboundHttp:
    """Shared sync client for outbound HTTP. Business code should use this instead of creating clients."""

    def __init__(self, client: httpx.Client | None = None, timeout: float | None = None):
        self._owns_client = client is None
        self._client = client or httpx.Client(
            timeout=httpx.Timeout(
                timeout if timeout is not None else settings.HTTP_TIMEOUT_SECONDS
            ),
            follow_redirects=False,
            headers={"User-Agent": USER_AGENT},
        )

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        headers = httpx.Headers(kwargs.pop("headers", None))
        headers.setdefault("User-Agent", USER_AGENT)
        try:
            return self._client.request(method, url, headers=headers, **kwargs)
        except httpx.TimeoutException as exc:
            raise OutboundTimeout(f"Timed out calling {url}") from exc
        except httpx.HTTPError as exc:
            raise OutboundUnavailable(f"Could not call {url}") from exc

    def get(self, url: str, **kwargs) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()


def get_http() -> OutboundHttp:
    """Return the process-wide outbound client used by views and tasks."""
    global _shared
    with _lock:
        if _shared is None:
            _shared = OutboundHttp()
            atexit.register(_shared.close)
        return _shared
