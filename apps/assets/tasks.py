from celery import shared_task

from .services import cleanup_assets


@shared_task
def cleanup_storage() -> dict[str, int]:
    return cleanup_assets()
