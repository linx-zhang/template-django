import pytest
from django.db import IntegrityError, transaction
from django.urls import reverse

from apps.accounts.models import User

pytestmark = pytest.mark.django_db


def test_admin_can_manage_users(admin_client, django_user_model):
    assert django_user_model is User
    assert admin_client.get(reverse("admin:accounts_user_changelist")).status_code == 200


def test_staff_without_permissions_cannot_list_users(client):
    staff = User.objects.create_user("staff", is_staff=True)
    client.force_login(staff)
    assert client.get(reverse("admin:accounts_user_changelist")).status_code == 403


def test_duplicate_username_rolls_back_both_writes():
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user("same")
        User.objects.create_user("same")
    assert not User.objects.filter(username="same").exists()
