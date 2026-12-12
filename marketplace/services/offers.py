
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import VerificationStatus

from ..models import Booking, BookingStatus, Offer, OfferStatus, RequestStatus, ServiceRequest
from django.db.models import Avg, Count
# a booking that is still "alive": waiting to happen, or already done
ACTIVE_BOOKING_STATUSES = (BookingStatus.CONFIRMED, BookingStatus.COMPLETED)


class OfferError(Exception):
    """A business rule was broken. The message is safe to show to the user."""


def has_active_booking(service_request):
    """True if the request already has a Confirmed or Completed booking."""
    return Booking.objects.filter(
        offer__service_request=service_request, status__in=ACTIVE_BOOKING_STATUSES
    ).exists()


def check_can_offer(provider, service_request):
    """Raise OfferError unless this provider may bid on this request right now."""
    if provider is None or provider.verification_status != VerificationStatus.APPROVED:
        raise OfferError("Only approved providers can submit offers.")
    if service_request.status != RequestStatus.OPEN:
        raise OfferError("This request is no longer open.")
    if has_active_booking(service_request):
        raise OfferError("This request already has a booking.")
    if Offer.objects.filter(service_request=service_request, service_provider=provider).exists():
        raise OfferError("You have already submitted an offer for this request.")


def submit_offer(provider, service_request, price, arrival_time):
    """Create a Pending offer. Rules: Approved provider, Open request, price > 0,
    future arrival time, one offer per provider per request."""
    if price is None or price <= 0:
        raise OfferError("Price must be greater than zero.")
    if arrival_time is None or arrival_time <= timezone.now():
        raise OfferError("Arrival time must be in the future.")

    with transaction.atomic():
        # re-read the request under a lock so we see its real, current status
        locked = ServiceRequest.objects.select_for_update().get(pk=service_request.pk)
        check_can_offer(provider, locked)
        try:
            return Offer.objects.create(
                service_request=locked, service_provider=provider,
                price=price, arrival_time=arrival_time,
            )
        except IntegrityError:
            # two clicks at the same moment: the DB unique constraint is the last line of defence
            raise OfferError("You have already submitted an offer for this request.")

def offers_for_request(service_request):
    """Offers shown to the customer on the request page (cheapest first)."""
    return (
        Offer.objects.filter(service_request=service_request)
        .select_related("service_provider__user", "booking")
        .annotate(
            provider_rating=Avg("service_provider__offers__booking__review__rating"),
            provider_reviews=Count("service_provider__offers__booking__review", distinct=True),
        )
        .order_by("price", "id")

    )


def _lock_request_and_offers(customer, offer_id):
    """Shared first steps of accept/reject. Must be called inside transaction.atomic().
    Locks the request and all its offers, and checks that the customer owns the request.
    Returns (service_request, chosen_offer)."""
    request_id = (
        Offer.objects.filter(pk=offer_id).values_list("service_request_id", flat=True).first()
    )
    if request_id is None:
        raise OfferError("Offer not found.")
    service_request = ServiceRequest.objects.select_for_update().get(pk=request_id)
    offers = list(Offer.objects.select_for_update().filter(service_request=service_request))
    if service_request.customer_id != customer.pk:
        raise OfferError("Offer not found.")  # same message: do not reveal other people's offers
    offer = next(o for o in offers if o.pk == offer_id)
    return service_request, offer


def reject_offer(customer, offer_id):
    """The customer turns down one Pending offer on their own Open request."""
    with transaction.atomic():
        service_request, offer = _lock_request_and_offers(customer, offer_id)
        if service_request.status != RequestStatus.OPEN:
            raise OfferError("This request is no longer open.")
        if offer.status != OfferStatus.PENDING:
            raise OfferError("Only pending offers can be rejected.")
        offer.status = OfferStatus.REJECTED
        offer.save(update_fields=["status"])
    return offer
def accept_offer(customer, offer_id):
    """Everything below happens in ONE transaction:
    if any step fails, nothing is saved (no half-accepted request)."""
    with transaction.atomic():
        # 1. lock the request and all its offers so two clicks cannot both win
        service_request, offer = _lock_request_and_offers(customer, offer_id)

        # 2. checks (owner is verified inside the helper)
        if service_request.status != RequestStatus.OPEN:
            raise OfferError("This request is no longer open.")
        if has_active_booking(service_request):
            raise OfferError("This request already has a booking.")
        if offer.status != OfferStatus.PENDING:
            raise OfferError("Only pending offers can be accepted.")

        # 3. chosen offer becomes Accepted
        offer.status = OfferStatus.ACCEPTED
        offer.save(update_fields=["status"])

        # 4. every other Pending offer on this request becomes Rejected
        Offer.objects.filter(
            service_request=service_request, status=OfferStatus.PENDING
        ).exclude(pk=offer.pk).update(status=OfferStatus.REJECTED)

        # 5. the booking copies the agreed time and price from the offer
        booking = Booking.objects.create(
            offer=offer, scheduled_time=offer.arrival_time, final_price=offer.price
        )

        # 6. the request is closed
        service_request.status = RequestStatus.CLOSED
        service_request.save(update_fields=["status"])
    return booking

def expire_requests(queryset):
    """Admin action: Open requests become Expired and their Pending offers Expired too.
    Closed requests are skipped because they already have a booking. Returns how many expired."""
    with transaction.atomic():
        ids = list(queryset.filter(status=RequestStatus.OPEN).values_list("pk", flat=True))
        Offer.objects.filter(
            service_request_id__in=ids, status=OfferStatus.PENDING
        ).update(status=OfferStatus.EXPIRED)
        ServiceRequest.objects.filter(pk__in=ids).update(status=RequestStatus.EXPIRED)
    return len(ids)