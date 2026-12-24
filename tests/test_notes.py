import pytest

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


def test_admin_can_list_notes(admin_client):
    create_note(title="visible")
    response = admin_client.get("/admin/notes/note/")
    assert response.status_code == 200
    assert b"visible" in response.content
