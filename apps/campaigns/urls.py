from django.urls import path

from .views import (
    CampaignActivateView,
    CampaignCancelView,
    CampaignDetailView,
    CampaignListCreateView,
    CampaignPauseView,
)

urlpatterns = [
    path("", CampaignListCreateView.as_view()),
    path("<uuid:campaign_id>/", CampaignDetailView.as_view()),
    path("<uuid:campaign_id>/activate/", CampaignActivateView.as_view()),
    path("<uuid:campaign_id>/pause/", CampaignPauseView.as_view()),
    path("<uuid:campaign_id>/cancel/", CampaignCancelView.as_view()),
]
