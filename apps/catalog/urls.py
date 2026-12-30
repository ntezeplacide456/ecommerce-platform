from django.urls import path

from .views import (
    PublicBusinessCatalogView,
    PublicCatalogCategoryListView,
    PublicCatalogProductDetailView,
    PublicCatalogProductListView,
)
from apps.catalog import views_web as catalog_web


urlpatterns = [
    path("", catalog_web.home, name="marketplace-home"),
    path("products/", PublicCatalogProductListView.as_view()),
    path("products/<uuid:product_id>/", PublicCatalogProductDetailView.as_view()),
    path("categories/", PublicCatalogCategoryListView.as_view()),
    path("businesses/<uuid:business_id>/products/", PublicBusinessCatalogView.as_view()),
]
