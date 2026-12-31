from django.urls import path

from .views import MediaDetailView, MediaUploadView

urlpatterns = [
    path("", MediaUploadView.as_view()),
    path("upload/", MediaUploadView.as_view()),
    path("<uuid:media_id>/", MediaDetailView.as_view()),
]
