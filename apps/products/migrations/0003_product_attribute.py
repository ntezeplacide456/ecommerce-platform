import uuid

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("attributes", "0001_initial"),
        ("products", "0002_generate_missing_product_skus"),
    ]

    operations = [
        migrations.CreateModel(
            name="ProductAttribute",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("attribute", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="product_links", to="attributes.attribute")),
                ("product", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attribute_links", to="products.product")),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=("product", "attribute"), name="unique_product_attribute"),
                ],
            },
        ),
    ]
