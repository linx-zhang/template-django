from django.db import transaction

from .models import Note


@transaction.atomic
def create_note(*, title: str, actor=None) -> Note:
    return Note.objects.create(title=title, created_by=actor, updated_by=actor)


@transaction.atomic
def update_note(note: Note, *, title: str, actor=None) -> Note:
    note.title = title
    note.updated_by = actor
    note.save(update_fields=["title", "updated_by", "updated_at"])
    return note


@transaction.atomic
def delete_note(note: Note) -> None:
    note.delete()
