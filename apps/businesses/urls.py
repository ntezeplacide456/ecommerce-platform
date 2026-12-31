from django.urls import path

from apps.memberships.views import InvitationListCreateView, MemberDetailView, MemberListView
from .views import (
    BusinessDetailView,
    BusinessListCreateView,
    BusinessPermissionCatalogView,
    BusinessPublishView,
    BusinessReviewView,
    BusinessRoleDetailView,
    BusinessRoleListCreateView,
    BusinessRolePermissionView,
    BusinessSubmitView,
    BusinessUnpublishView,
)

urlpatterns = [
    path("", BusinessListCreateView.as_view()),
    path("<uuid:business_id>/", BusinessDetailView.as_view()),
    path("<uuid:business_id>/submit/", BusinessSubmitView.as_view()),
    path("<uuid:business_id>/publish/", BusinessPublishView.as_view()),
    path("<uuid:business_id>/unpublish/", BusinessUnpublishView.as_view()),
    path("<uuid:business_id>/review/<str:action>/", BusinessReviewView.as_view()),
    path("<uuid:business_id>/permissions/", BusinessPermissionCatalogView.as_view()),
    path("<uuid:business_id>/roles/", BusinessRoleListCreateView.as_view()),
    path("<uuid:business_id>/roles/<uuid:role_id>/", BusinessRoleDetailView.as_view()),
    path(
        "<uuid:business_id>/roles/<uuid:role_id>/permissions/",
        BusinessRolePermissionView.as_view(),
    ),
    path("<uuid:business_id>/members/", MemberListView.as_view()),
    path("<uuid:business_id>/members/<uuid:member_id>/", MemberDetailView.as_view()),
    path("<uuid:business_id>/invitations/", InvitationListCreateView.as_view()),
]
