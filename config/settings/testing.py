# import os

# import os

from .base import *  # noqa: F403

# DEBUG = False
# EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
# SECRET_KEY = "012e97bc45e5977dcf6825756299aedf72869d6985bd9f30b5615135881d024b"
# PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
# DATABASES["default"]["CONN_MAX_AGE"] = 0  # noqa: F405
# DATABASES["default"]["TEST"] = {"NAME": "test_ecommerce"}  # noqa: F405
# CACHES["default"]["LOCATION"] = os.environ.get(  # noqa: F405
#     "REDIS_CACHE_URL",
#     "redis://127.0.0.1:6379/11",
# )  # noqa: F405
# CELERY_BROKER_URL = "memory://"
# CELERY_RESULT_BACKEND = "cache+memory://"
# CHANNEL_LAYERS = {
#     "default": {
#         "BACKEND": "channels.layers.InMemoryChannelLayer",
#     }
# }
# config/settings/testing.py
from .base import *  # noqa: F403

DEBUG = False
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
SECRET_KEY = "012e97bc45e5977dcf6825756299aedf72869d6985bd9f30b5615135881d024b"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Hardcode DB (no env)
DATABASES["default"].update(  # noqa: F405
    {  # noqa: F405
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        "USER": os.environ.get("POSTGRES_USER", "ecommerce"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "change-me"),
        "NAME": os.environ.get("POSTGRES_DB", "ecommerce"),
        "CONN_MAX_AGE": 0,
        "TEST": {"NAME": "test_ecommerce"},
    }
)

# Hardcode cache — no Redis in tests
CACHES = {  # noqa: F405
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "test-cache",
    }
}

# Hardcode Celery — no Redis in tests
CELERY_BROKER_URL = "memory://"
CELERY_RESULT_BACKEND = "cache+memory://"

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels.layers.InMemoryChannelLayer",
    }
}
