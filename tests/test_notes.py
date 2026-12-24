import pytest
from django.db import IntegrityError, transaction

from apps.accounts.models import User
from apps.notes.models import Note
from apps.notes.services import create_note, delete_note, update_note

pytestmark = pytest.mark.django_db


def test_default_manager_hides_soft_deleted_notes():
    actor = User.objects.create_user("editor")
    note = create_note(title="keep", actor=actor)
    update_note(note, title="changed", actor=actor)
    delete_note(note)

    assert not Note.objects.filter(pk=note.pk).exists()
    deleted = Note.all_objects.get(pk=note.pk)
    assert deleted.deleted_at is not None
    assert deleted.created_by == actor
    assert deleted.updated_by == actor
    assert deleted.title == "changed"


def test_soft_deleted_slug_can_be_reused():
    create_note(title="Same", slug="same")
    with pytest.raises(ValueError, match="slug already exists"):
        create_note(title="Other", slug="same")
    delete_note(Note.objects.get(slug="same"))
    reused = create_note(title="Same again", slug="same")
    assert reused.slug == "same"


def test_alive_slug_unique_constraint():
    create_note(title="One", slug="one")
    with pytest.raises(IntegrityError), transaction.atomic():
        Note.all_objects.create(title="Two", slug="one")


def test_admin_can_list_notes(admin_client):
    create_note(title="visible")
    response = admin_client.get("/admin/notes/note/")
    assert response.status_code == 200
    assert b"visible" in response.content


def test_anonymous_cannot_list_notes(client):
    response = client.get("/admin/notes/note/")
    assert response.status_code == 302
    assert "/admin/login/" in response["Location"]
