from django.urls import path

from .views import InventoryAdjustView, InventoryInitializeView

urlpatterns = [
    path("initialize/", InventoryInitializeView.as_view()),
    path("adjust/", InventoryAdjustView.as_view()),
]
