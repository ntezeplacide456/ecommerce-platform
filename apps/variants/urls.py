from django.urls import path

from .views import VariantDetailView, VariantListCreateView

urlpatterns = [
    path("", VariantListCreateView.as_view()),
    path("<uuid:variant_id>/", VariantDetailView.as_view()),
]
