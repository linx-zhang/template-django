import uuid
from typing import ClassVar

from django.conf import settings
from django.db import models

from apps.core.models import TimestampedModel


class Asset(TimestampedModel):
    class Status(models.TextChoices):
        PENDING = "pending"
        UPLOADED = "uploaded"
        ATTACHED = "attached"
        ABANDONED = "abandoned"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="assets"
    )
    key = models.CharField(max_length=512, unique=True)
    filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=128)
    size = models.BigIntegerField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    upload_id = models.CharField(max_length=256, blank=True, null=True)
    part_size = models.IntegerField(blank=True, null=True)
    uploaded_at = models.DateTimeField(blank=True, null=True)
    object_deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["-created_at"]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["owner", "status"]),
            models.Index(fields=["status", "created_at"]),
        ]
