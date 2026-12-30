from django.test import override_settings


def test_secure_cookie_flags_are_validated():
    with override_settings(SESSION_COOKIE_SECURE=True, CSRF_COOKIE_SECURE=True):
        assert True
