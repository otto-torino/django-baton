from django.urls import path

from .views import (
    DashboardTabView,
    GetAppListJsonView,
    ObjectSwitchView,
    SummarizeView,
    VisionView,
    TranslateView,
    GenerateImageView,
    CorrectView,
    SuggestTagsView,
    CreateTagsView,
)

urlpatterns = [
    path("app-list-json/", GetAppListJsonView.as_view(), name="baton-app-list-json"),
    path("object-switch/", ObjectSwitchView.as_view(), name="baton-object-switch"),
    path("dashboard-tab/<int:index>/", DashboardTabView.as_view(), name="baton-dashboard-tab"),
    path("translate/", TranslateView.as_view(), name="baton-translate"),
    path("summarize/", SummarizeView.as_view(), name="baton-summarize"),
    path("vision/", VisionView.as_view(), name="baton-vision"),
    path("generate-image/", GenerateImageView.as_view(), name="baton-generate-image"),
    path("correct/", CorrectView.as_view(), name="baton-correct"),
    path("suggest-tags/", SuggestTagsView.as_view(), name="baton-suggest-tags"),
    path("create-tags/", CreateTagsView.as_view(), name="baton-create-tags"),
]
