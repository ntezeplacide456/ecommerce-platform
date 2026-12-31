import uuid

from django.db import migrations


def generate_missing_skus(apps, schema_editor):
    Product = apps.get_model("products", "Product")
    alias = schema_editor.connection.alias
    for product in Product.objects.using(alias).filter(sku="").iterator():
        product.sku = f"SKU-{uuid.uuid4().hex[:12].upper()}"
        product.save(update_fields=["sku"], using=alias)


class Migration(migrations.Migration):
    dependencies = [
        ("products", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(generate_missing_skus, migrations.RunPython.noop),
    ]
