from django.views.generic import TemplateView

from accounts.mixins import CustomerRequiredMixin, ProviderRequiredMixin, StaffRequiredMixin
from accounts.models import ProviderProfile, VerificationStatus

from ..models import Booking, BookingStatus, Offer, OfferStatus, RequestStatus, ServiceRequest
from ..services.matching import matching_requests_for
from ..services.reviews import rating_summary
from ..services.stats import platform_stats


# The mixin comes FIRST so its role check runs before the view's own logic
class CustomerDashboardView(CustomerRequiredMixin, TemplateView):
    template_name = "marketplace/customer_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        mine = ServiceRequest.objects.filter(customer=user)
        context["total_requests"] = mine.count()
        context["open_requests"] = mine.filter(status=RequestStatus.OPEN).count()
        context["recent_requests"] = mine.select_related("category").order_by("-id")[:5]
        # offers on my open requests that still wait for my decision
        context["pending_offers"] = Offer.objects.filter(
            service_request__customer=user,
            service_request__status=RequestStatus.OPEN,
            status=OfferStatus.PENDING,
        ).count()
        context["confirmed_bookings"] = Booking.objects.filter(
            offer__service_request__customer=user, status=BookingStatus.CONFIRMED
        ).count()
        # lists for the "Received offers" and "Bookings" tables
        context["recent_offers"] = Offer.objects.filter(
            service_request__customer=user,
            service_request__status=RequestStatus.OPEN,
            status=OfferStatus.PENDING,
        ).select_related("service_provider__user", "service_request__category").order_by("-id")[:5]
        context["recent_bookings"] = Booking.objects.filter(
            offer__service_request__customer=user
        ).select_related("offer__service_provider__user", "offer__service_request__category").order_by("-id")[:5]
        return context


class ProviderDashboardView(ProviderRequiredMixin, TemplateView):
    template_name = "marketplace/provider_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        profile = ProviderProfile.objects.filter(user=user).first()
        context["profile"] = profile
        if profile and profile.verification_status == VerificationStatus.APPROVED:
            matching = matching_requests_for(profile)
            context["matching_count"] = matching.count()
            context["recent_matching"] = matching[:5]
        context["pending_offers"] = Offer.objects.filter(
            service_provider__user=user, status=OfferStatus.PENDING
        ).count()
        context["confirmed_bookings"] = Booking.objects.filter(
            offer__service_provider__user=user, status=BookingStatus.CONFIRMED
        ).count()
        context["rating"] = rating_summary(profile) if profile else None
        bookings = Booking.objects.filter(offer__service_provider__user=user)
        context["completed_jobs"] = bookings.filter(status=BookingStatus.COMPLETED).count()
        context["my_bookings"] = bookings.select_related(
            "offer__service_request__category", "offer__service_request__customer"
        ).order_by("-id")[:5]
        context["my_offers"] = Offer.objects.filter(service_provider__user=user).select_related(
            "service_request__category"
        ).order_by("-id")[:5]
        return context


class StaffStatsView(StaffRequiredMixin, TemplateView):
    """Staff-only statistics. The numbers come from services/stats.py."""
    template_name = "marketplace/staff_stats.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["stats"] = platform_stats()
        return context