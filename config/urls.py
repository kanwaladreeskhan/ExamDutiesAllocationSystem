"""Root URL configuration."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("login/", auth_views.LoginView.as_view(template_name="login.html"), name="login"),
    path("manage/", include("roster.data_urls")),
    path("", include("roster.urls")),
]