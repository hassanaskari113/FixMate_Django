from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", views.UserLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("provider/profile/", views.ProviderProfileEditView.as_view(), name="provider_profile_edit"),
    path("provider/verification/", views.VerificationStatusView.as_view(), name="verification_status"),
]