# from .base import *  # noqa: F403

# DEBUG = True
# EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
# ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "web"]
# CSRF_TRUSTED_ORIGINS = ["http://localhost", "http://127.0.0.1"]
# from .base import *  # noqa: F403

# DEBUG = True
# EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
# ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "web"]
# CSRF_TRUSTED_ORIGINS = ["http://localhost", "http://127.0.0.1"]

# config/settings/development.py
# from .base import *  # noqa: F403

# DEBUG = True
# EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
# ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "web"]
# CSRF_TRUSTED_ORIGINS = ["http://localhost", "http://127.0.0.1"]

# REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = [  # noqa: F405
#     "rest_framework.renderers.JSONRenderer",
#     "rest_framework.renderers.BrowsableAPIRenderer",
# # ]
# import os

# from .base import *  # noqa: F403

# DEBUG = True
# SECRET_KEY = os.environ.get(
#     "DJANGO_SECRET_KEY",
#     "012e97bc45e5977dcf6825756299aedf72869d6985bd9f30b5615135881d024b",
# )
# EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
# ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "web"]
# CSRF_TRUSTED_ORIGINS = ["http://localhost", "http://127.0.0.1"]

# # Add DRF's browsable API in development so you can POST from the browser
# # (Swagger UI at /api/docs/ works regardless of this).
# REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = [  # noqa: F405
#     "rest_framework.renderers.JSONRenderer",
#     "rest_framework.renderers.BrowsableAPIRenderer",
# ]
# REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["auth_register"] = "1000/hour"  # noqa: F405
# REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["auth_login"] = "1000/min"  # noqa: F405
# REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["auth_verify"] = "1000/hour"  # noqa: F405
# REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["auth_password"] = "1000/hour"  # noqa: F405
import os

from .base import *  # noqa: F403

DEBUG = True
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "012e97bc45e5977dcf6825756299aedf72869d6985bd9f30b5615135881d024b",
)
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "web"]
CSRF_TRUSTED_ORIGINS = ["http://localhost", "http://127.0.0.1"]

# Both JSON (API clients) and HTML form input (browsable API) in development
REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = [  # noqa: F405
    "rest_framework.renderers.JSONRenderer",
    "rest_framework.renderers.BrowsableAPIRenderer",
]
REST_FRAMEWORK["DEFAULT_PARSER_CLASSES"] = [  # noqa: F405
    "rest_framework.parsers.JSONParser",
    "rest_framework.parsers.FormParser",
    "rest_framework.parsers.MultiPartParser",
]
# config/settings/development.py
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["auth_register"] = "1000/hour"  # noqa: F405
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["auth_login"] = "1000/min"     # noqa: F405
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["auth_verify"] = "1000/hour"   # noqa: F405
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["auth_password"] = "1000/hour"  # noqa: F405, S105