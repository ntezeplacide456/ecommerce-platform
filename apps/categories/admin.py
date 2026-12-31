from django.contrib import admin

from .models import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "slug",
        "parent",
        "publication_status",
        "visibility",
        "sort_order",
    )
    list_filter = ("publication_status", "visibility")
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("sort_order", "name")
    autocomplete_fields = ("parent",)
    fieldsets = (
        ("Category", {"fields": ("name", "slug", "parent", "description")}),
        ("Storefront", {"fields": ("publication_status", "visibility", "sort_order")}),
        ("SEO", {"fields": ("seo_title", "seo_description"), "classes": ("collapse",)}),
    )
