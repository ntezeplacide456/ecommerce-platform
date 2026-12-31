from django.urls import path
from .views import business_payment_settings_page, customer_order_payment_page
from .views import BusinessOrderListView, BusinessPaymentMethodDetailView, BusinessPaymentMethodsView, BusinessPaymentSubmissionListView, CartView, CheckoutView, CustomerOrderListView, OrderPaymentInstructionsView, ReviewOfflinePaymentView, SubmitOfflinePaymentView

urlpatterns = [
    path("orders/<uuid:order_id>/pay/", customer_order_payment_page, name="customer-order-payment"),
    path("businesses/<uuid:business_id>/manage/payments/", business_payment_settings_page, name="business-payment-settings"),
    path("businesses/<uuid:business_id>/cart/", CartView.as_view()),
    path("businesses/<uuid:business_id>/checkout/", CheckoutView.as_view()),
    path("orders/", CustomerOrderListView.as_view()),
    path("orders/<uuid:order_id>/payment-instructions/", OrderPaymentInstructionsView.as_view()),
    path("orders/<uuid:order_id>/payments/", SubmitOfflinePaymentView.as_view()),
    path("businesses/<uuid:business_id>/orders/", BusinessOrderListView.as_view()),
    path("businesses/<uuid:business_id>/payment-methods/", BusinessPaymentMethodsView.as_view()),
    path("businesses/<uuid:business_id>/payment-methods/<uuid:method_id>/", BusinessPaymentMethodDetailView.as_view()),
    path("businesses/<uuid:business_id>/payments/", BusinessPaymentSubmissionListView.as_view()),
    path("businesses/<uuid:business_id>/payments/<uuid:payment_id>/<str:action>/", ReviewOfflinePaymentView.as_view()),
]
