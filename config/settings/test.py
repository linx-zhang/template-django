from .base import *

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
# pytest-django creates the test database, which must bypass the pooler.
DATABASES["default"]["PORT"] = env.int("POSTGRES_PORT", default=15433)
DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = False
DATABASES["default"]["OPTIONS"] = {"connect_timeout": 3}
