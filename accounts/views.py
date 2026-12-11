from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from .forms import LoginForm, ProfileForm, ProviderProfileForm, RegisterForm
from .mixins import ProviderRequiredMixin
from .models import ProviderProfile, RoleStatus, User, VerificationStatus


def dashboard_url_for(user):
    """Where each kind of user lands after login. Staff is decided by is_staff, not role.
    Only URL *names* are used, so accounts never imports from marketplace."""
    if user.is_staff:
        return reverse("admin:index")  # becomes staff_stats in Phase 4
    if user.role == RoleStatus.PROVIDER:
        return reverse("provider_dashboard")
    return reverse("customer_dashboard")


class RegisterView(CreateView):
    model = User
    form_class = RegisterForm
    template_name = "accounts/register.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:  # already logged in: skip the form
            return redirect(dashboard_url_for(request.user))
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        self.object = form.save()  # UserCreationForm hashes the password
        login(self.request, self.object)  # log the new user in immediately
        messages.success(self.request, "Welcome to FixMate! Your account is ready.")
        return redirect(dashboard_url_for(self.object))


class UserLoginView(LoginView):
    authentication_form = LoginForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        # used when there is no ?next= in the URL
        return dashboard_url_for(self.request.user)


class ProfileView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "accounts/profile.html"
    success_url = reverse_lazy("profile")

    def get_object(self, queryset=None):
        return self.request.user  # users can only ever edit themselves

    def form_valid(self, form):
        messages.success(self.request, "Profile updated.")
        return super().form_valid(form)


# ---------- Phase 2: provider profile ----------
class ProviderProfileEditView(ProviderRequiredMixin, UpdateView):
    """One view for both 'create' and 'edit': get_object returns the provider's own
    profile, or a fresh unsaved one if they have none yet."""
    form_class = ProviderProfileForm
    template_name = "accounts/provider_profile_form.html"
    success_url = reverse_lazy("verification_status")

    def get_object(self, queryset=None):
        profile = ProviderProfile.objects.filter(user=self.request.user).first()
        return profile or ProviderProfile(user=self.request.user)  # always my own profile

    def form_valid(self, form):
        profile = form.save(commit=False)
        profile.user = self.request.user
        # a rejected provider who edits goes back into the review queue
        if profile.pk and profile.verification_status == VerificationStatus.REJECTED:
            profile.verification_status = VerificationStatus.PENDING
        profile.save()
        form.save_m2m()  # services and areas are saved after the profile row exists
        messages.success(self.request, "Provider profile saved. An admin will review it.")
        return redirect(self.success_url)


class VerificationStatusView(ProviderRequiredMixin, TemplateView):
    template_name = "accounts/verification_status.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["profile"] = ProviderProfile.objects.filter(user=self.request.user).first()
        return context