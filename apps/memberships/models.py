import hashlib
import secrets
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class BusinessMembership(models.Model):
    class Status(models.TextChoices):
        INVITED = "INVITED", "Invited"
        ACTIVE = "ACTIVE", "Active"
        SUSPENDED = "SUSPENDED", "Suspended"
        REMOVED = "REMOVED", "Removed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business", on_delete=models.CASCADE, related_name="memberships"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="business_memberships",
    )
    role = models.ForeignKey(
        "authorization.Role",
        on_delete=models.PROTECT,
        related_name="memberships",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_membership_invitations",
    )
    joined_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("business", "user"),
                condition=models.Q(status="ACTIVE"),
                name="unique_active_business_membership",
            ),
            models.CheckConstraint(
                condition=models.Q(joined_at__isnull=True) | ~models.Q(status="REMOVED"),
                name="removed_membership_not_joined",
            ),
        ]
        indexes = [
            models.Index(fields=("business", "status"), name="membership_business_status_idx"),
            models.Index(fields=("user", "status"), name="membership_user_status_idx"),
        ]

    def clean(self):
        if self.role_id and self.role.business_id != self.business_id:
            from django.core.exceptions import ValidationError

            raise ValidationError("Role must belong to the membership business.")


class BusinessInvitation(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        DECLINED = "DECLINED", "Declined"
        REVOKED = "REVOKED", "Revoked"
        EXPIRED = "EXPIRED", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business", on_delete=models.CASCADE, related_name="invitations"
    )
    email = models.EmailField()
    role = models.ForeignKey(
        "authorization.Role", on_delete=models.PROTECT, related_name="invitations"
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_business_invitations",
    )
    token_hash = models.CharField(max_length=64, unique=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @staticmethod
    def hash_token(token):
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @classmethod
    def issue(cls, business, email, role, invited_by, lifetime_seconds=604800):
        raw = secrets.token_urlsafe(32)
        invitation = cls.objects.create(
            business=business,
            email=email.lower(),
            role=role,
            invited_by=invited_by,
            token_hash=cls.hash_token(raw),
            expires_at=timezone.now() + timezone.timedelta(seconds=lifetime_seconds),
        )
        return invitation, raw

    def is_usable(self):
        return self.status == self.Status.PENDING and self.expires_at > timezone.now()
