from django.urls import path

from .dashboard import BusinessDashboardSummaryView
from .views import (
    BusinessOrderListView,
    BusinessPaymentMethodDetailView,
    BusinessPaymentMethodsView,
    BusinessPaymentSubmissionListView,
    CartItemDetailView,
    CartView,
    CheckoutView,
    CustomerCartView,
    CustomerOrderDetailView,
    CustomerOrderListView,
    OrderPaymentInstructionsView,
    ReviewOfflinePaymentView,
    SubmitOfflinePaymentView,
)

urlpatterns = [
    path("businesses/<uuid:business_id>/dashboard/", BusinessDashboardSummaryView.as_view()),
    path("cart/", CustomerCartView.as_view()),
    path("cart/items/<uuid:item_id>/", CartItemDetailView.as_view()),
    path("businesses/<uuid:business_id>/cart/", CartView.as_view()),
    path("businesses/<uuid:business_id>/checkout/", CheckoutView.as_view()),
    path("orders/", CustomerOrderListView.as_view()),
    path("orders/<uuid:order_id>/", CustomerOrderDetailView.as_view()),
    path("orders/<uuid:order_id>/payment-instructions/", OrderPaymentInstructionsView.as_view()),
    path("orders/<uuid:order_id>/payments/", SubmitOfflinePaymentView.as_view()),
    path("businesses/<uuid:business_id>/orders/", BusinessOrderListView.as_view()),
    path("businesses/<uuid:business_id>/payment-methods/", BusinessPaymentMethodsView.as_view()),
    path(
        "businesses/<uuid:business_id>/payment-methods/<uuid:method_id>/",
        BusinessPaymentMethodDetailView.as_view(),
    ),
    path("businesses/<uuid:business_id>/payments/", BusinessPaymentSubmissionListView.as_view()),
    path(
        "businesses/<uuid:business_id>/payments/<uuid:payment_id>/<str:action>/",
        ReviewOfflinePaymentView.as_view(),
    ),
]
