import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
from django.db.models import Q


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("businesses", "0001_initial"),
        ("products", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(name="Cart", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("status", models.CharField(choices=[("ACTIVE","Active"),("CONVERTED","Converted"),("ABANDONED","Abandoned")], default="ACTIVE", max_length=16)),
            ("currency", models.CharField(default="RWF", max_length=3)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("updated_at", models.DateTimeField(auto_now=True)),
            ("business", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="carts", to="businesses.business")),
            ("customer", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="shopping_carts", to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="Order", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("number", models.CharField(max_length=32, unique=True)),
            ("status", models.CharField(choices=[("PENDING_PAYMENT","Pending payment"),("CONFIRMED","Confirmed"),("PROCESSING","Processing"),("COMPLETED","Completed"),("CANCELLED","Cancelled")], default="PENDING_PAYMENT", max_length=24)),
            ("currency", models.CharField(default="RWF", max_length=3)),
            ("subtotal", models.DecimalField(decimal_places=2, max_digits=14)),
            ("shipping_total", models.DecimalField(decimal_places=2, default=0, max_digits=14)),
            ("grand_total", models.DecimalField(decimal_places=2, max_digits=14)),
            ("customer_name", models.CharField(max_length=200)),
            ("customer_email", models.EmailField(max_length=254)),
            ("shipping_address", models.JSONField(default=dict)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("updated_at", models.DateTimeField(auto_now=True)),
            ("business", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="orders", to="businesses.business")),
            ("customer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="orders", to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="CartItem", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("quantity", models.PositiveIntegerField()),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("updated_at", models.DateTimeField(auto_now=True)),
            ("cart", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="commerce.cart")),
            ("product", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="cart_items", to="products.product")),
        ]),
        migrations.CreateModel(name="OrderItem", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("product_name", models.CharField(max_length=240)),
            ("sku", models.CharField(blank=True, max_length=100)),
            ("quantity", models.PositiveIntegerField()),
            ("unit_price", models.DecimalField(decimal_places=2, max_digits=14)),
            ("line_total", models.DecimalField(decimal_places=2, max_digits=14)),
            ("order", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="commerce.order")),
            ("product", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="order_items", to="products.product")),
        ]),
        migrations.AddConstraint(model_name="cart", constraint=models.UniqueConstraint(condition=Q(status="ACTIVE"), fields=("business","customer"), name="unique_active_cart_business_customer")),
        migrations.AddIndex(model_name="cart", index=models.Index(fields=["business","customer","status"], name="cart_business_customer_idx")),
        migrations.AddConstraint(model_name="cartitem", constraint=models.UniqueConstraint(fields=("cart","product"), name="unique_product_per_cart")),
        migrations.AddConstraint(model_name="cartitem", constraint=models.CheckConstraint(condition=Q(quantity__gte=1), name="cart_item_quantity_positive")),
        migrations.AddIndex(model_name="order", index=models.Index(fields=["business","status","created_at"], name="order_business_status_idx")),
        migrations.AddIndex(model_name="order", index=models.Index(fields=["customer","created_at"], name="order_customer_created_idx")),
        migrations.AddConstraint(model_name="orderitem", constraint=models.CheckConstraint(condition=Q(quantity__gte=1), name="order_item_quantity_positive")),
    ]
