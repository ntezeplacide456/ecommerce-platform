from django.urls import path

from .views import (
    PromotionActivateView,
    PromotionCancelView,
    PromotionDetailView,
    PromotionListCreateView,
    PromotionPauseView,
)

urlpatterns = [
    path("", PromotionListCreateView.as_view()),
    path("<uuid:promotion_id>/", PromotionDetailView.as_view()),
    path("<uuid:promotion_id>/activate/", PromotionActivateView.as_view()),
    path("<uuid:promotion_id>/pause/", PromotionPauseView.as_view()),
    path("<uuid:promotion_id>/cancel/", PromotionCancelView.as_view()),
]
