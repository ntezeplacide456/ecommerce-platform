import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.authorization.models import PlatformRole
from apps.businesses.models import Business
from apps.businesses.services import register_business


@pytest.mark.django_db
def test_unprivileged_user_cannot_approve_business():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="customer@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    owner = User.objects.create_user(
        email="pending-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=owner,
        data={
            "name": "Pending Shop",
            "contact_email": "pending@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    client = APIClient()
    client.force_authenticate(user)
    response = client.post(
        f"/api/v1/platform/businesses/{business.id}/approve/",
        {},
        format="json",
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_verification_officer_can_approve_pending_business():
    call_command("seed_permissions")
    officer = User.objects.create_user(
        email="officer@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    role = PlatformRole.objects.get(name="Business Verification Officer")
    role.users.add(officer)
    owner = User.objects.create_user(
        email="approved-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=owner,
        data={
            "name": "Approved Shop",
            "contact_email": "approved@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    business.approval_status = Business.ApprovalStatus.PENDING
    business.save(update_fields=["approval_status"])
    client = APIClient()
    client.force_authenticate(officer)
    response = client.post(
        f"/api/v1/platform/businesses/{business.id}/approve/",
        {},
        format="json",
    )
    assert response.status_code == 200
    business.refresh_from_db()
    assert business.approval_status == Business.ApprovalStatus.APPROVED
