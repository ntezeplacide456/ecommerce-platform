from django.urls import path

from .views import InventoryAdjustView

urlpatterns = [
    path("adjust/", InventoryAdjustView.as_view()),
]
