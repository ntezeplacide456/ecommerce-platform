import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("businesses", "0001_initial"),
        ("products", "0001_initial"),
        ("commerce", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="OfflinePaymentMethod",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("scope", models.CharField(choices=[("BUSINESS", "Business"), ("PRODUCT", "Product")], default="BUSINESS", max_length=16)),
                ("method_type", models.CharField(choices=[("MOBILE_MONEY", "Mobile money"), ("MOMO_PAY", "MoMo Pay")], default="MOBILE_MONEY", max_length=20)),
                ("recipient_name", models.CharField(max_length=200)),
                ("phone_number", models.CharField(blank=True, max_length=32)),
                ("payment_code", models.CharField(blank=True, max_length=80)),
                ("instructions", models.CharField(blank=True, max_length=500)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("business", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="offline_payment_methods", to="businesses.business")),
                ("product", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="offline_payment_methods", to="products.product")),
            ],
            options={"ordering": ("-created_at",)},
        ),
        migrations.CreateModel(
            name="OfflinePaymentSubmission",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=14)),
                ("payer_phone", models.CharField(blank=True, max_length=32)),
                ("transaction_reference", models.CharField(max_length=120)),
                ("proof_url", models.URLField(blank=True, max_length=1000)),
                ("status", models.CharField(choices=[("SUBMITTED", "Submitted"), ("VERIFIED", "Verified"), ("REJECTED", "Rejected")], default="SUBMITTED", max_length=16)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("review_note", models.CharField(blank=True, max_length=500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("customer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="offline_payment_submissions", to=settings.AUTH_USER_MODEL)),
                ("order", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payment_submissions", to="commerce.order")),
                ("payment_method", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="submissions", to="commerce.offlinepaymentmethod")),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reviewed_offline_payments", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("-created_at",)},
        ),
        migrations.AddConstraint(model_name="offlinepaymentmethod", constraint=models.CheckConstraint(condition=Q(scope="BUSINESS", product__isnull=True) | Q(scope="PRODUCT", product__isnull=False), name="offline_payment_scope_product_consistent")),
        migrations.AddConstraint(model_name="offlinepaymentsubmission", constraint=models.UniqueConstraint(fields=("order", "transaction_reference"), name="unique_order_payment_reference")),
        migrations.AddIndex(model_name="offlinepaymentsubmission", index=models.Index(fields=["order", "status"], name="offline_payment_order_status_idx")),
    ]
