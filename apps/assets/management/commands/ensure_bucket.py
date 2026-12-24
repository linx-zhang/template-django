from django.core.management.base import BaseCommand

from apps.assets.s3 import ensure_bucket


class Command(BaseCommand):
    help = "Create the private bucket and apply the configured CORS allowlist."

    def handle(self, *args, **options):
        ensure_bucket()
        self.stdout.write(self.style.SUCCESS("bucket ready"))
