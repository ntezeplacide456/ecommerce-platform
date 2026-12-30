from django.urls import path

from .views import CategoryDetailView, CategoryListCreateView, CategoryTreeView

urlpatterns = [
    path("", CategoryListCreateView.as_view()),
    path("tree/", CategoryTreeView.as_view()),
    path("<uuid:category_id>/", CategoryDetailView.as_view()),
]
