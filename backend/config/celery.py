import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")
app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task
def ping() -> str:
    """Side-effect-free queue probe; feature tasks belong in apps/<feature>/tasks.py."""
    return "pong"
