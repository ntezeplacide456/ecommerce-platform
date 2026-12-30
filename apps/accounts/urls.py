from django.urls import path

from .views import AccountBusinessesView, ProfileView

urlpatterns = [
    path("profile/", ProfileView.as_view()),
    path("businesses/", AccountBusinessesView.as_view()),
]
