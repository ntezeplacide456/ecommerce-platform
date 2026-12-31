from django.contrib import admin

from .models import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        "name", "slug", "parent", "business", "publication_status", "visibility", "sort_order",
    )
    list_filter = ("publication_status", "visibility", "business")
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("sort_order", "name")
    autocomplete_fields = ("parent",)
    fieldsets = (
        ("Category", {"fields": ("name", "slug", "parent", "business", "description")}),
        ("Storefront", {"fields": ("publication_status", "visibility", "sort_order")}),
        ("SEO", {"fields": ("seo_title", "seo_description"), "classes": ("collapse",)}),
    )

    def save_model(self, request, obj, form, change):
        # Leave Business empty to publish a shared platform taxonomy category.
        super().save_model(request, obj, form, change)
