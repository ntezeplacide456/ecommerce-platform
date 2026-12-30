import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User


@pytest.mark.django_db
def test_verified_profile_update():
    user = User.objects.create_user(
        email="profile@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    client = APIClient()
    client.force_authenticate(user)
    response = client.patch("/api/v1/account/profile/", {"first_name": "Safe"}, format="json")
    assert response.status_code == 200
    assert response.data["first_name"] == "Safe"
