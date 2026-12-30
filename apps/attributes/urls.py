from django.urls import path

from .views import AttributeDetailView, AttributeListCreateView

urlpatterns = [
    path("", AttributeListCreateView.as_view()),
    path("<uuid:attribute_id>/", AttributeDetailView.as_view()),
]
