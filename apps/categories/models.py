import uuid

from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    class PublicationStatus(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"

    class Visibility(models.TextChoices):
        PUBLIC = "PUBLIC", "Public"
        HIDDEN = "HIDDEN", "Hidden"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parent = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True, related_name="children"
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220)
    description = models.TextField(blank=True)
    publication_status = models.CharField(
        max_length=16,
        choices=PublicationStatus.choices,
        default=PublicationStatus.DRAFT,
    )
    visibility = models.CharField(
        max_length=16, choices=Visibility.choices, default=Visibility.PUBLIC
    )
    sort_order = models.PositiveIntegerField(default=0)
    seo_title = models.CharField(max_length=200, blank=True)
    seo_description = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("slug",), name="unique_global_category_slug"),
        ]
        indexes = [
            models.Index(
                fields=("parent", "publication_status"), name="category_parent_status_idx"
            ),
        ]
        ordering = ("sort_order", "name")

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:220] or "category"
            candidate = base
            suffix = 2
            queryset = Category.objects.filter(slug=candidate)
            if self.pk:
                queryset = queryset.exclude(pk=self.pk)
            while queryset.exists():
                candidate = f"{base}-{suffix}"
                suffix += 1
                queryset = Category.objects.filter(slug=candidate)
                if self.pk:
                    queryset = queryset.exclude(pk=self.pk)
            self.slug = candidate
        super().save(*args, **kwargs)
