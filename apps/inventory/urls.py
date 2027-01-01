from django.urls import path

from .views import InventoryAdjustView, InventoryInitializeView, InventoryListView

urlpatterns = [
    path("", InventoryListView.as_view()),
    path("initialize/", InventoryInitializeView.as_view()),
    path("adjust/", InventoryAdjustView.as_view()),
]
