from django.contrib import admin

from .models import (
    Cart,
    CartItem,
    OfflinePaymentMethod,
    OfflinePaymentSubmission,
    Order,
    OrderItem,
)


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ("product", "quantity", "created_at", "updated_at")


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("id", "business", "customer", "status", "currency", "updated_at")
    list_filter = ("status", "currency")
    search_fields = ("business__name", "customer__email")
    inlines = (CartItemInline,)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        "product", "product_name", "sku", "quantity", "unit_price", "line_total"
    )


class OfflinePaymentSubmissionInline(admin.TabularInline):
    model = OfflinePaymentSubmission
    extra = 0
    readonly_fields = (
        "payment_method",
        "customer",
        "amount",
        "transaction_reference",
        "status",
        "reviewed_by",
        "reviewed_at",
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "number", "business", "customer", "status", "grand_total", "currency", "created_at"
    )
    list_filter = ("status", "currency", "created_at")
    search_fields = ("number", "business__name", "customer__email")
    readonly_fields = (
        "number",
        "business",
        "customer",
        "subtotal",
        "shipping_total",
        "grand_total",
        "created_at",
        "updated_at",
    )
    inlines = (OrderItemInline, OfflinePaymentSubmissionInline)


@admin.register(OfflinePaymentMethod)
class OfflinePaymentMethodAdmin(admin.ModelAdmin):
    list_display = ("business", "scope", "product", "method_type", "recipient_name", "is_active")
    list_filter = ("scope", "method_type", "is_active")
    search_fields = ("business__name", "recipient_name", "phone_number", "payment_code")


@admin.register(OfflinePaymentSubmission)
class OfflinePaymentSubmissionAdmin(admin.ModelAdmin):
    list_display = ("order", "amount", "transaction_reference", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("order__number", "transaction_reference", "customer__email")
    readonly_fields = (
        "order",
        "payment_method",
        "customer",
        "amount",
        "payer_phone",
        "transaction_reference",
        "proof_url",
        "created_at",
    )
