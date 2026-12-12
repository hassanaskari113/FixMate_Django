"""Business rules for bookings (Section 11.6)."""
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from ..models import Booking, BookingStatus, RequestStatus, ServiceRequest
from .offers import has_active_booking


class BookingError(Exception):
    """A business rule was broken. The message is safe to show to the user."""


def bookings_for_user(user):
    """Only the bookings this person takes part in (as customer or as provider).
    Views fetch through this, so someone else's booking is a 404."""
    return (
        Booking.objects.filter(
            Q(offer__service_request__customer=user) | Q(offer__service_provider__user=user)
        )
        .select_related(
            "offer__service_request__category",
            "offer__service_request__customer",
            "offer__service_provider__user",
        )
    )


def _lock_booking(booking_id):
    booking = Booking.objects.select_for_update().filter(pk=booking_id).first()
    if booking is None:
        raise BookingError("Booking not found.")
    return booking


def _is_customer(user, booking):
    return booking.offer.service_request.customer_id == user.pk


def _is_provider(user, booking):
    return booking.offer.service_provider.user_id == user.pk


def try_reopen(booking):
    """After a cancellation: put the request back to Open, but only if
    (1) its scheduled time is still in the future and (2) it has no other active booking.
    The cancelled offer stays Accepted (history); the other offers stay Rejected,
    so only providers who have not bid yet can send new offers. Returns True if reopened."""
    service_request = ServiceRequest.objects.select_for_update().get(
        pk=booking.offer.service_request_id
    )
    if service_request.status != RequestStatus.CLOSED:  # e.g. Expired stays Expired
        return False
    if booking.scheduled_time <= timezone.now():
        return False
    if has_active_booking(service_request):  # the cancelled booking no longer counts
        return False
    service_request.status = RequestStatus.OPEN
    service_request.save(update_fields=["status"])
    return True


def cancel_booking(user, booking_id, reason):
    """Customer or the booking's provider cancels a Confirmed booking. Reason is required.
    Returns True if the request was reopened."""
    reason = (reason or "").strip()
    if not reason:
        raise BookingError("Please give a reason for the cancellation.")
    with transaction.atomic():
        booking = _lock_booking(booking_id)
        if not (_is_customer(user, booking) or _is_provider(user, booking)):
            raise BookingError("Booking not found.")  # do not reveal other people's bookings
        if booking.status != BookingStatus.CONFIRMED:
            raise BookingError("Only confirmed bookings can be cancelled.")
        booking.status = BookingStatus.CANCELLED
        booking.cancellation_reason = reason
        booking.save(update_fields=["status", "cancellation_reason"])
        return try_reopen(booking)


def complete_booking(user, booking_id):
    """Only the customer marks a Confirmed booking as completed (the provider cannot)."""
    with transaction.atomic():
        booking = _lock_booking(booking_id)
        if not _is_customer(user, booking):
            raise BookingError("Only the customer can mark a booking as completed.")
        if booking.status != BookingStatus.CONFIRMED:
            raise BookingError("Only confirmed bookings can be completed.")
        booking.status = BookingStatus.COMPLETED
        booking.save(update_fields=["status"])
    return booking