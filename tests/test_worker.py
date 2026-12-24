import os
import subprocess
import time

from celery.exceptions import TimeoutError as CeleryTimeoutError

from config.celery import app, ping


def test_worker_consumes_ping():
    env = os.environ.copy()
    env["DJANGO_SETTINGS_MODULE"] = "config.settings.test"
    env["CELERY_TASK_ALWAYS_EAGER"] = "0"
    worker = subprocess.Popen(
        [
            "uv",
            "run",
            "celery",
            "-A",
            "config.celery",
            "worker",
            "--pool=solo",
            "--loglevel=WARNING",
            "--without-gossip",
            "--without-mingle",
            "--without-heartbeat",
        ],
        env=env,
    )
    try:
        deadline = time.time() + 20
        app.conf.task_always_eager = False
        app.conf.task_ignore_result = False
        last_error = None
        while time.time() < deadline:
            try:
                result = ping.apply_async()
                assert result.get(timeout=5) == "pong"
                assert result.get(timeout=5) == "pong"
                return
            except (AssertionError, CeleryTimeoutError, OSError) as exc:
                last_error = exc
                time.sleep(0.5)
        raise AssertionError(f"worker did not consume ping: {last_error}")
    finally:
        worker.terminate()
        worker.wait(timeout=10)
