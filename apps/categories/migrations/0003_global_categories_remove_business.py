from django.db import migrations, models
from django.utils.text import slugify


def make_categories_global(apps, schema_editor):
    Category = apps.get_model("categories", "Category")
    ProductCategory = apps.get_model("products", "ProductCategory")
    canonical_by_slug = {}

    categories = list(Category.objects.all().order_by("created_at", "id"))
    for category in categories:
        base_slug = (category.slug or slugify(category.name) or "category")[:220]
        slug_key = base_slug.casefold()
        canonical = canonical_by_slug.get(slug_key)

        if canonical is None:
            category.slug = base_slug
            # Keep the legacy business FK intact until RemoveField drops the column.
            # Setting it to NULL here violates the existing NOT NULL constraint.
            category.save(update_fields=["slug"])
            canonical_by_slug[slug_key] = category
            continue

        Category.objects.filter(parent_id=category.pk).update(parent_id=canonical.pk)

        links = ProductCategory.objects.filter(category_id=category.pk)
        for link in list(links):
            existing = ProductCategory.objects.filter(
                product_id=link.product_id,
                category_id=canonical.pk,
            ).first()
            if existing:
                if link.is_primary and not existing.is_primary:
                    existing.is_primary = True
                    existing.save(update_fields=["is_primary"])
                link.delete()
            else:
                link.category_id = canonical.pk
                link.save(update_fields=["category"])

        category.delete()


class Migration(migrations.Migration):
    dependencies = [
        ("categories", "0002_admin_managed_global_categories"),
        ("products", "0002_generate_missing_product_skus"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="category",
            name="unique_category_slug_per_business",
        ),
        migrations.RemoveConstraint(
            model_name="category",
            name="unique_global_category_slug",
        ),
        migrations.RemoveIndex(
            model_name="category",
            name="category_business_parent_idx",
        ),
        migrations.RemoveIndex(
            model_name="category",
            name="category_business_status_idx",
        ),
        migrations.RunPython(make_categories_global, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="category",
            name="business",
        ),
        migrations.AddConstraint(
            model_name="category",
            constraint=models.UniqueConstraint(
                fields=("slug",),
                name="unique_global_category_slug",
            ),
        ),
        migrations.AddIndex(
            model_name="category",
            index=models.Index(
                fields=["parent", "publication_status"],
                name="category_parent_status_idx",
            ),
        ),
    ]
