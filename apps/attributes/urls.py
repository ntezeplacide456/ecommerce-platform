from django.urls import path

from .views import AttributeDetailView, AttributeListCreateView, AttributeValueDetailView, AttributeValueListCreateView

urlpatterns = [
    path("", AttributeListCreateView.as_view()),
    path("<uuid:attribute_id>/", AttributeDetailView.as_view()),
    path("<uuid:attribute_id>/values/", AttributeValueListCreateView.as_view()),
    path("<uuid:attribute_id>/values/<uuid:value_id>/", AttributeValueDetailView.as_view()),
]
