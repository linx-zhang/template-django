from django.db import IntegrityError, transaction
from django.utils.text import slugify

from .models import Note


@transaction.atomic
def create_note(*, title: str, actor=None, slug: str | None = None) -> Note:
    try:
        return Note.objects.create(
            title=title,
            slug=slugify(slug or title) or "note",
            created_by=actor,
            updated_by=actor,
        )
    except IntegrityError as exc:
        raise ValueError("slug already exists") from exc


@transaction.atomic
def update_note(note: Note, *, title: str, actor=None, slug: str | None = None) -> Note:
    note.title = title
    if slug is not None:
        note.slug = slugify(slug) or "note"
    note.updated_by = actor
    try:
        note.save(update_fields=["title", "slug", "updated_by", "updated_at"])
    except IntegrityError as exc:
        raise ValueError("slug already exists") from exc
    return note


@transaction.atomic
def delete_note(note: Note) -> None:
    note.delete()
