from django.urls import path

from .views import (
    BulkProductCreateView,
    BulkProductUpdateView,
    BusinessProductDetailView,
    BusinessProductListCreateView,
    ProductPublicationView,
)

urlpatterns = [
    path("", BusinessProductListCreateView.as_view()),
    path("bulk-create/", BulkProductCreateView.as_view()),
    path("bulk-update/", BulkProductUpdateView.as_view()),
    path("<uuid:product_id>/", BusinessProductDetailView.as_view()),
    path("<uuid:product_id>/publish/", ProductPublicationView.as_view(), {"action": "publish"}),
    path("<uuid:product_id>/unpublish/", ProductPublicationView.as_view(), {"action": "unpublish"}),
    path("<uuid:product_id>/archive/", ProductPublicationView.as_view(), {"action": "archive"}),
]
