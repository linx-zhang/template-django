from typing import ClassVar

from django.db import models

from apps.core.models import AuditedModel


class Note(AuditedModel):
    title = models.CharField(max_length=120)

    class Meta:
        ordering: ClassVar[list[str]] = ["-created_at"]

    def __str__(self) -> str:
        return self.title
