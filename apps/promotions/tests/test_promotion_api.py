import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.businesses.services import register_business


@pytest.mark.django_db
def test_cross_business_promotion_is_denied():
    call_command("seed_permissions")
    owner_a = User.objects.create_user(
        email="promotion-a@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    owner_b = User.objects.create_user(
        email="promotion-b@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    register_business(
        user=owner_a,
        data={
            "name": "Promotion A",
            "contact_email": "promotion-a@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    business_b = register_business(
        user=owner_b,
        data={
            "name": "Promotion B",
            "contact_email": "promotion-b@example.com",
            "country": "US",
            "city": "Portland",
        },
    )
    client = APIClient()
    client.force_authenticate(owner_a)
    response = client.post(
        f"/api/v1/businesses/{business_b.id}/promotions/",
        {
            "name": "Cross tenant",
            "promotion_type": "BUSINESS_WIDE",
            "discount_type": "PERCENTAGE",
            "discount_value": "10",
            "starts_at": "2026-12-27T00:00:00Z",
            "ends_at": "2026-12-28T00:00:00Z",
        },
        format="json",
    )
    assert response.status_code == 403
