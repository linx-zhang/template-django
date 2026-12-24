from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Project user. Extend here without swapping AUTH_USER_MODEL after migration."""
