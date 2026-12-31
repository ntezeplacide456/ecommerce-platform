from django.urls import path

from .views import AttributeDetailView, AttributeListCreateView, AttributeValueListCreateView

urlpatterns = [
    path("", AttributeListCreateView.as_view()),
    path("<uuid:attribute_id>/", AttributeDetailView.as_view()),
    path("<uuid:attribute_id>/values/", AttributeValueListCreateView.as_view()),
]
