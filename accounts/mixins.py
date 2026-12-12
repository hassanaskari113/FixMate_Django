from django.contrib.auth.mixins import UserPassesTestMixin

from .models import RoleStatus, VerificationStatus


class RoleRequiredMixin(UserPassesTestMixin):
    """Base guard. Anonymous users are redirected to login;
    logged-in users with the wrong role get a 403 page."""

    required_role = None

    def test_func(self):
        user = self.request.user
        # staff are identified by is_staff, never by role, so they are not customers/providers
        return user.is_authenticated and not user.is_staff and user.role == self.required_role


class CustomerRequiredMixin(RoleRequiredMixin):
    required_role = RoleStatus.CUSTOMER


class ProviderRequiredMixin(RoleRequiredMixin):
    required_role = RoleStatus.PROVIDER


class ApprovedProviderRequiredMixin(ProviderRequiredMixin):
    """Provider whose profile has been approved by an admin (used from Phase 2)."""

    def test_func(self):
        if not super().test_func():
            return False
        profile = getattr(self.request.user, "provider_profile", None)
        return profile is not None and profile.verification_status == VerificationStatus.APPROVED

class CustomerOrProviderRequiredMixin(UserPassesTestMixin):
    """For pages both roles share (e.g. booking detail). Staff are still excluded.
    Whether the person may see a particular object is checked again in the view's queryset."""

    def test_func(self):
        user = self.request.user
        return (
            user.is_authenticated and not user.is_staff
            and user.role in (RoleStatus.CUSTOMER, RoleStatus.PROVIDER)
        )

class StaffRequiredMixin(UserPassesTestMixin):
    """Staff-only pages (identified by is_staff, never by role).
    Anonymous users are sent to login; logged-in non-staff users get a 403."""

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.is_staff