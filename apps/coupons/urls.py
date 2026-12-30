from django.urls import path

from .views import CouponDeactivateView, CouponDetailView, CouponListCreateView

urlpatterns = [
    path("", CouponListCreateView.as_view()),
    path("<uuid:coupon_id>/", CouponDetailView.as_view()),
    path("<uuid:coupon_id>/deactivate/", CouponDeactivateView.as_view()),
]
