import uuid


# from django.core.exceptions import ValidationError
# from django.db import IntegrityError, models, transaction
# from django.utils.text import slugify
# from django.conf import settings

# def _normalize_permission_code(raw_code: str, fallback_name: str = "") -> str:
#     source = (raw_code or "").strip()
#     if not source:
#         source = (fallback_name or "").strip()
#     normalized = slugify(source).replace("-", ".").strip(".")
#     if normalized:
#         return normalized[:100]
#     return f"perm.{uuid.uuid4().hex[:12]}"
# class Permission(models.Model):
#     CODE_MAX_LENGTH = 100

#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     code = models.CharField(max_length=CODE_MAX_LENGTH, unique=True)
#     name = models.CharField(max_length=150)
#     description = models.CharField(max_length=255, blank=True)
#     is_platform_permission = models.BooleanField(default=False)

#     class Meta:
#         ordering = ("code",)

#     def __str__(self):
#         return self.code

#     def clean(self):
#         errors = {}
#         normalized = _normalize_permission_code(self.code, self.name)
#         if not (self.code or "").strip() and not (self.name or "").strip():
#             errors["code"] = "Provide a permission code or name."
#         self.code = normalized
#         if errors:
#             raise ValidationError(errors)

#     def _next_candidate_code(self, base: str, attempt: int) -> str:
#         if attempt == 0:
#             return base[: self.CODE_MAX_LENGTH]
#         suffix = f".{uuid.uuid4().hex[:6]}" if attempt > 20 else f"_{attempt}"
#         return f"{base[: self.CODE_MAX_LENGTH - len(suffix)]}{suffix}"

#     def save(self, *args, **kwargs):
#         base = _normalize_permission_code(self.code, self.name)
#         max_retries = 25

#         for attempt in range(max_retries):
#             candidate = self._next_candidate_code(base, attempt)
#             qs = Permission.objects.filter(code=candidate)
#             if self.pk:
#                 qs = qs.exclude(pk=self.pk)
#             if qs.exists():
#                 continue

#             self.code = candidate
#             try:
#                 with transaction.atomic():
#                     return super().save(*args, **kwargs)
#             except IntegrityError as exc:
#                 if (
                    "authorization_permission_code_key" not in str(exc)
                    and attempt == max_retries - 1
                ):
#                     raise
#                 if attempt == max_retries - 1:
#                     raise

#         raise IntegrityError("Unable to allocate a unique Permission.code after retries.")


# class Role(models.Model):
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     business = models.ForeignKey(
#         "businesses.Business",
#         on_delete=models.CASCADE,
#         related_name="roles",
#     )
#     name = models.CharField(max_length=100)
#     description = models.CharField(max_length=255, blank=True)
#     is_system = models.BooleanField(default=False)
#     permissions = models.ManyToManyField(Permission, blank=True, related_name="business_roles")
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     class Meta:
#         constraints = [
#             models.UniqueConstraint(
#                 fields=("business", "name"), name="unique_role_name_per_business"
#             ),
#         ]
#         indexes = [models.Index(fields=("business", "name"), name="role_business_name_idx")]

#     def __str__(self):
#         return f"{self.business_id}:{self.name}"


# class PlatformRole(models.Model):
#     class Name(models.TextChoices):
#         PLATFORM_OWNER = "Platform Owner", "Platform Owner"
#         PLATFORM_ADMINISTRATOR = "Platform Administrator", "Platform Administrator"
#         BUSINESS_VERIFICATION_OFFICER = (
#             "Business Verification Officer",
#             "Business Verification Officer",
#         )
#         PLATFORM_SUPPORT_AGENT = "Platform Support Agent", "Platform Support Agent"
#         REGISTERED_USER = "Registered User", "Registered User"

#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     name = models.CharField(max_length=100, choices=Name.choices, unique=True)
#     description = models.CharField(max_length=255, blank=True)
#     permissions = models.ManyToManyField(Permission, blank=True, related_name="platform_roles")
#     users = models.ManyToManyField(
#         settings.AUTH_USER_MODEL,
#         blank=True,
#         related_name="platform_roles",
#     )
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction
from django.utils.text import slugify


def _normalize_permission_code(raw_code: str, fallback_name: str = "") -> str:
    source = (raw_code or "").strip()
    if source:
        parts = [slugify(part) for part in source.replace("-", ".").split(".") if part.strip()]
        normalized = ".".join(part for part in parts if part)
    else:
        normalized = slugify((fallback_name or "").strip()).replace("-", ".").strip(".")
    return normalized[:100] or f"perm.{uuid.uuid4().hex[:12]}"


def generate_unique_permission_code(
    raw_code: str = "",
    fallback_name: str = "",
    *,
    exclude_pk=None,
    max_length: int = 100,
) -> str:
    base = _normalize_permission_code(raw_code, fallback_name)
    if not base:
        base = "perm"
    base = base[:80]

    qs = Permission.objects.all()
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)

    if not qs.filter(code=base).exists():
        return base[:max_length]

    for counter in range(2, 100):
        suffix = f".{counter}"
        candidate = f"{base[: max_length - len(suffix)]}{suffix}"
        if not qs.filter(code=candidate).exists():
            return candidate

    suffix = f".{uuid.uuid4().hex[:8]}"
    return f"{base[: max_length - len(suffix)]}{suffix}"


class Permission(models.Model):
    CODE_MAX_LENGTH = 100

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=CODE_MAX_LENGTH, unique=True, blank=True)
    name = models.CharField(max_length=150)
    description = models.CharField(max_length=255, blank=True)
    is_platform_permission = models.BooleanField(default=False)

    class Meta:
        ordering = ("code",)

    def __str__(self):
        return self.code

    def clean(self):
        if not (self.code or "").strip() and not (self.name or "").strip():
            raise ValidationError({"code": "Provide a permission code or name."})
        if (self.code or "").strip():
            self.code = _normalize_permission_code(self.code)[: self.CODE_MAX_LENGTH]

    def _next_candidate_code(self, base: str, attempt: int) -> str:
        if attempt == 0:
            return base[: self.CODE_MAX_LENGTH]
        suffix = f".{uuid.uuid4().hex[:6]}" if attempt > 20 else f".{attempt + 1}"
        return f"{base[: self.CODE_MAX_LENGTH - len(suffix)]}{suffix}"

    def save(self, *args, **kwargs):
        explicit_code = (self.code or "").strip()
        if explicit_code:
            base = _normalize_permission_code(explicit_code)
            # Keep explicit code if it isn't already taken by another row; otherwise append suffix.
            qs = Permission.objects.filter(code=base[: self.CODE_MAX_LENGTH])
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if not qs.exists():
                self.code = base[: self.CODE_MAX_LENGTH]
                return super().save(*args, **kwargs)
        else:
            base = _normalize_permission_code("", self.name)

        max_retries = 25
        for attempt in range(max_retries):
            candidate = self._next_candidate_code(base, attempt)
            qs = Permission.objects.filter(code=candidate)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                continue

            self.code = candidate
            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError as exc:
                if (
                    "authorization_permission_code_key" not in str(exc)
                    and attempt == max_retries - 1
                ):
                    raise
                if attempt == max_retries - 1:
                    raise

        raise IntegrityError("Unable to allocate a unique Permission.code after retries.")


class Role(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business",
        on_delete=models.CASCADE,
        related_name="roles",
    )
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255, blank=True)
    is_system = models.BooleanField(default=False)
    permissions = models.ManyToManyField(Permission, blank=True, related_name="business_roles")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("business", "name"), name="unique_role_name_per_business"
            ),
        ]
        indexes = [models.Index(fields=("business", "name"), name="role_business_name_idx")]

    def __str__(self):
        return f"{self.business_id}:{self.name}"


class PlatformRole(models.Model):
    class Name(models.TextChoices):
        PLATFORM_OWNER = "Platform Owner", "Platform Owner"
        PLATFORM_ADMINISTRATOR = "Platform Administrator", "Platform Administrator"
        BUSINESS_VERIFICATION_OFFICER = (
            "Business Verification Officer",
            "Business Verification Officer",
        )
        PLATFORM_SUPPORT_AGENT = "Platform Support Agent", "Platform Support Agent"
        REGISTERED_USER = "Registered User", "Registered User"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, choices=Name.choices, unique=True)
    description = models.CharField(max_length=255, blank=True)
    permissions = models.ManyToManyField(Permission, blank=True, related_name="platform_roles")
    users = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="platform_roles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
