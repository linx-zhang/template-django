from typing import ClassVar

from django.db import models
from django.utils.text import slugify

from apps.core.models import AuditedModel


class Note(AuditedModel):
    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140)

    class Meta:
        ordering: ClassVar[list[str]] = ["-created_at"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["slug"],
                condition=models.Q(deleted_at__isnull=True),
                name="notes_slug_alive",
            )
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title) or "note"
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.title
