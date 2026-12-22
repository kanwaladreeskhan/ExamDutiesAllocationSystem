from django.urls import path
from . import views
from roster.views import custom_login_view

urlpatterns = [
    path("login/", custom_login_view, name="login"),
    path("redirect/", views.post_login_redirect, name="post_login_redirect"),
]