from django.core.cache import cache


def test_redis_cache_round_trip():
    cache.set("template:cache", "ok", timeout=5)
    assert cache.get("template:cache") == "ok"
    cache.delete("template:cache")
