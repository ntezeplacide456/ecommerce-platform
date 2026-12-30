import pytest
from rest_framework.test import APIClient

from apps.accounts.models import OneTimeToken, User


@pytest.mark.django_db
def test_registration_requires_verification():
    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "email": "new@example.com",
            "password": "StrongPassword123!",
            "password_confirm": "StrongPassword123!",
            "first_name": "New",
            "last_name": "User",
        },
        format="json",
    )
    assert response.status_code == 201
    user = User.objects.get(email="new@example.com")
    assert not user.email_verified
    assert not user.check_password("wrong")


@pytest.mark.django_db
def test_email_verification_single_use():
    user = User.objects.create_user(email="verify@example.com", password="StrongPassword123!")
    token = OneTimeToken.issue(user, OneTimeToken.Purpose.EMAIL_VERIFICATION, 3600)
    client = APIClient()
    first = client.post("/api/v1/auth/verify-email/", {"token": token}, format="json")
    second = client.post("/api/v1/auth/verify-email/", {"token": token}, format="json")
    assert first.status_code == 200
    assert second.status_code == 400
    user.refresh_from_db()
    assert user.email_verified


@pytest.mark.django_db
def test_login_disabled_account_is_rejected():
    user = User.objects.create_user(
        email="disabled@example.com",
        password="StrongPassword123!",
        is_active=False,
    )
    client = APIClient()
    response = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "StrongPassword123!"},
        format="json",
    )
    assert response.status_code == 401
