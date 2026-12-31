from django.urls import path
from .views import BusinessOrderListView, CartView, CheckoutView, CustomerOrderListView

urlpatterns = [
    path("businesses/<uuid:business_id>/cart/", CartView.as_view()),
    path("businesses/<uuid:business_id>/checkout/", CheckoutView.as_view()),
    path("orders/", CustomerOrderListView.as_view()),
    path("businesses/<uuid:business_id>/orders/", BusinessOrderListView.as_view()),
]
