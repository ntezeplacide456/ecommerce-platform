from django.db import migrations, models
from django.utils.text import slugify


def make_categories_global(apps, schema_editor):
    Category = apps.get_model("categories", "Category")
    used_slugs = set()

    for category in Category.objects.all().order_by("created_at", "id").iterator():
        base = (category.slug or slugify(category.name) or "category")[:200]
        candidate = base
        if candidate in used_slugs:
            candidate = f"{base[:190]}-{str(category.pk).replace('-', '')[:8]}"
            suffix = 2
            while candidate in used_slugs:
                candidate = f"{base[:185]}-{str(category.pk).replace('-', '')[:8]}-{suffix}"
                suffix += 1

        category.slug = candidate
        category.business_id = None
        category.save(update_fields=["slug", "business"])
        used_slugs.add(candidate)


class Migration(migrations.Migration):
    dependencies = [
        ("categories", "0002_admin_managed_global_categories"),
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
