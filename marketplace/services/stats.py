"""Numbers for the staff statistics page (Section 12). Read-only, no HTTP code."""
from django.db.models import Avg

from accounts.models import ProviderProfile, RoleStatus, User, VerificationStatus

from ..models import Booking, BookingStatus, RequestStatus, Review, ServiceRequest


def platform_stats():
    reviews = Review.objects.aggregate(average=Avg("rating"))
    return {
        "total_users": User.objects.filter(is_staff=False).count(),
        "customers": User.objects.filter(is_staff=False, role=RoleStatus.CUSTOMER).count(),
        "providers": User.objects.filter(is_staff=False, role=RoleStatus.PROVIDER).count(),
        "pending_providers": ProviderProfile.objects.filter(
            verification_status=VerificationStatus.PENDING
        ).count(),
        "approved_providers": ProviderProfile.objects.filter(
            verification_status=VerificationStatus.APPROVED
        ).count(),
        "total_requests": ServiceRequest.objects.count(),
        "open_requests": ServiceRequest.objects.filter(status=RequestStatus.OPEN).count(),
        "total_bookings": Booking.objects.count(),
        "confirmed_bookings": Booking.objects.filter(status=BookingStatus.CONFIRMED).count(),
        "completed_bookings": Booking.objects.filter(status=BookingStatus.COMPLETED).count(),
        "cancelled_bookings": Booking.objects.filter(status=BookingStatus.CANCELLED).count(),
        "total_reviews": Review.objects.count(),
        "average_rating": reviews["average"],
    }