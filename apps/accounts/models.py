from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Project user. Extend here without swapping AUTH_USER_MODEL after migration."""

    storage_quota_bytes = models.BigIntegerField(null=True, blank=True)
