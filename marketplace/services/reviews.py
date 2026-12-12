from django.db import IntegrityError, transaction
from django.db.models import Avg, Count

from ..models import Booking, BookingStatus, Review, ReviewImage


class ReviewError(Exception):
    """A business rule was broken. The message is safe to show to the user."""


def create_review(user, booking_id, rating, text, images=()):
    """The customer reviews one Completed booking, once.
    Rules: booking is COMP, user is that booking's customer, no review yet,
    rating 1 to 5. The review and its images are saved together or not at all."""
    if rating not in (1, 2, 3, 4, 5):
        raise ReviewError("Rating must be between 1 and 5.")

    with transaction.atomic():
        booking = (
            Booking.objects.select_for_update()
            .select_related("offer__service_request")
            .filter(pk=booking_id)
            .first()
        )
        # same message for "missing" and "not yours": do not reveal other people's bookings
        if booking is None or booking.offer.service_request.customer_id != user.pk:
            raise ReviewError("Booking not found.")
        if booking.status != BookingStatus.COMPLETED:
            raise ReviewError("You can only review a completed booking.")
        if Review.objects.filter(booking=booking).exists():
            raise ReviewError("You have already reviewed this booking.")
        try:
            review = Review.objects.create(booking=booking, rating=rating, text=text)
        except IntegrityError:  # two submits at once: the OneToOne column is the last defence
            raise ReviewError("You have already reviewed this booking.")
        for image in images:
            ReviewImage.objects.create(review=review, image=image)
    return review


def reviews_for_provider(provider):
    """All reviews of this provider's jobs, newest first (with their images)."""
    return (
        Review.objects.filter(booking__offer__service_provider=provider)
        .select_related("booking__offer__service_request__category",
                        "booking__offer__service_request__customer")
        .prefetch_related("review_images")
        .order_by("-id")
    )


def rating_summary(provider):
    """Returns {'average': float or None, 'count': int} for a provider."""
    data = Review.objects.filter(booking__offer__service_provider=provider).aggregate(
        average=Avg("rating"), count=Count("id")
    )
    return data