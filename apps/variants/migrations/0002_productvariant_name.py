from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("variants", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="productvariant",
            name="name",
            field=models.CharField(blank=True, default="", max_length=200),
            preserve_default=False,
        ),
    ]
