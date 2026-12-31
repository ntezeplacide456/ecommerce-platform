from django.urls import path

from .views import MediaDetailView, MediaUploadView

urlpatterns = [
    path("upload/", MediaUploadView.as_view()),
    path("<uuid:media_id>/", MediaDetailView.as_view()),
]
