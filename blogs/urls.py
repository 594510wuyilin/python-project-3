from django.contrib.auth import views as auth
from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("signup/", views.signup, name="signup"),
    path("login/", auth.LoginView.as_view(template_name="blogs/account.html"), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("posts/new/", views.new_post, name="new_post"),
    path("posts/<int:pk>/edit/", views.edit_post, name="edit_post"),
]
