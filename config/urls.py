"""Root URL configuration."""
from django.contrib import admin
from django.urls import include, path
from roster.views import custom_login_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("login/", custom_login_view, name="login"),
    path("manage/", include("roster.data_urls")),
    path("", include("roster.urls")),
]