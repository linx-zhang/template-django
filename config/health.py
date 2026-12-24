from botocore.exceptions import BotoCoreError, ClientError
from django.core.cache import cache
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views.decorators.http import require_safe
from redis.exceptions import RedisError

from apps.assets.s3 import bucket_ready


@require_safe
def live(request):
    return JsonResponse({"status": "ok"})


@require_safe
def ready(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    try:
        cache.set("health:ready", "1", timeout=5)
        if cache.get("health:ready") != "1":
            raise RedisError
    except (RedisError, OSError, TimeoutError):
        return JsonResponse({"status": "unavailable"}, status=503)
    try:
        bucket_ready()
    except (BotoCoreError, ClientError, OSError, TimeoutError):
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ready"})
