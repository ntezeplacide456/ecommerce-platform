from django.urls import path

from .views import (
    PlatformApproveView,
    PlatformBusinessDetailView,
    PlatformBusinessListView,
    PlatformOverviewView,
    PlatformPendingBusinessesView,
    PlatformReinstateView,
    PlatformRejectView,
    PlatformSuspendView,
    PlatformUsersView,
)

urlpatterns = [
    path("overview/", PlatformOverviewView.as_view()),
    path("businesses/", PlatformBusinessListView.as_view()),
    path("businesses/pending/", PlatformPendingBusinessesView.as_view()),
    path("businesses/<uuid:business_id>/", PlatformBusinessDetailView.as_view()),
    path(
        "businesses/<uuid:business_id>/approve/",
        PlatformApproveView.as_view(),
        name="platform-business-approve",
    ),
    path(
        "businesses/<uuid:business_id>/reject/",
        PlatformRejectView.as_view(),
        name="platform-business-reject",
    ),
    path(
        "businesses/<uuid:business_id>/suspend/",
        PlatformSuspendView.as_view(),
        name="platform-business-suspend",
    ),
    path(
        "businesses/<uuid:business_id>/reinstate/",
        PlatformReinstateView.as_view(),
        name="platform-business-reinstate",
    ),
    path("users/", PlatformUsersView.as_view()),
]
