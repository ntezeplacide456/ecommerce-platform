import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.businesses.models import Business
from apps.businesses.services import register_business
from apps.memberships.models import BusinessMembership


@pytest.mark.django_db
def test_unverified_user_cannot_register_business():
    user = User.objects.create_user(email="unverified@example.com", password="StrongPassword123!")
    client = APIClient()
    client.force_authenticate(user)
    response = client.post(
        "/api/v1/businesses/",
        {
            "name": "Not Verified",
            "contact_email": "shop@example.com",
            "country": "US",
            "city": "Seattle",
        },
        format="json",
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_create_business_creates_owner_membership():
    user = User.objects.create_user(
        email="owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    from django.core.management import call_command

    call_command("seed_permissions")
    client = APIClient()
    client.force_authenticate(user)
    response = client.post(
        "/api/v1/businesses/",
        {
            "name": "Owner Shop",
            "contact_email": "shop@example.com",
            "country": "US",
            "city": "Seattle",
        },
        format="json",
    )
    assert response.status_code == 201
    business = Business.objects.get(owner=user)
    assert business.approval_status == Business.ApprovalStatus.DRAFT
    assert business.publication_status == Business.PublicationStatus.UNPUBLISHED
    assert BusinessMembership.objects.filter(
        business=business,
        user=user,
        status=BusinessMembership.Status.ACTIVE,
        role__name="BUSINESS_OWNER",
    ).exists()


@pytest.mark.django_db
def test_cross_tenant_member_access_is_denied():
    owner_a = User.objects.create_user(
        email="owner-a@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    owner_b = User.objects.create_user(
        email="owner-b@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    from django.core.management import call_command

    call_command("seed_permissions")
    register_business(
        user=owner_a,
        data={
            "name": "Business A",
            "contact_email": "a@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    business_b = register_business(
        user=owner_b,
        data={
            "name": "Business B",
            "contact_email": "b@example.com",
            "country": "US",
            "city": "Portland",
        },
    )
    client = APIClient()
    client.force_authenticate(owner_a)
    response = client.get(f"/api/v1/businesses/{business_b.id}/members/")
    assert response.status_code == 403
