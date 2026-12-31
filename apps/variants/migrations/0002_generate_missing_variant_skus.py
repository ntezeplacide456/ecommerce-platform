import uuid

from django.db import migrations


def generate_missing_variant_skus(apps, schema_editor):
    ProductVariant = apps.get_model("variants", "ProductVariant")
    alias = schema_editor.connection.alias
    for variant in ProductVariant.objects.using(alias).filter(sku="").iterator():
        product_prefix = str(variant.product_id).replace("-", "")[:6].upper()
        variant.sku = f"VAR-{product_prefix}-{uuid.uuid4().hex[:8].upper()}"
        variant.save(update_fields=["sku"], using=alias)


class Migration(migrations.Migration):
    dependencies = [
        ("variants", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(generate_missing_variant_skus, migrations.RunPython.noop),
    ]
