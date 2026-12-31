import pytest
from django.core.management import call_command
from django.test import Client

from apps.accounts.models import User
from apps.businesses.services import register_business


@pytest.mark.django_db
def test_business_portal_pages_use_a_separate_uncached_shell():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="portal-shell@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=user,
        data={
            "name": "Portal Shell Business",
            "contact_email": "portal@example.com",
            "country": "Rwanda",
            "city": "Kigali",
        },
    )
    prefix = f"/businesses/{business.id}/manage"
    paths = [
        f"{prefix}/",
        f"{prefix}/profile/",
        f"{prefix}/products/",
        f"{prefix}/orders/",
        f"{prefix}/payments/",
        f"{prefix}/payment-reviews/",
        f"{prefix}/team/",
    ]

    client = Client()
    for path in paths:
        response = client.get(path)

        assert response.status_code == 200, path
        html = response.content.decode()
        assert "data-business-portal" in html, path
        assert "business-sidebar" in html, path
        assert "navbar__inner" not in html, path
        assert "business-portal.js" in html, path
        assert "no-store" in response.headers.get("Cache-Control", ""), path
