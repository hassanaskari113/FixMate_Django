from django.db.models import Exists, OuterRef, Q

from accounts.models import VerificationStatus

from ..models import Offer, RequestStatus, ServiceRequest


def matching_requests_for(provider):
    """Requests this provider may see. Rules (Section 11.4):
    provider Approved + request Open + request category is one of the provider's
    service categories + a provider area name appears in the request location text."""
    if provider is None or provider.verification_status != VerificationStatus.APPROVED:
        return ServiceRequest.objects.none()

    category_ids = provider.services.values_list("category_id", flat=True)
    area_names = list(provider.service_areas.values_list("name", flat=True))
    if not area_names:
        return ServiceRequest.objects.none()

    area_filter = Q()
    for name in area_names:
        area_filter |= Q(location__icontains=name)  # case-insensitive text match, no geolocation

    already_offered = Offer.objects.filter(service_request=OuterRef("pk"), service_provider=provider)
    return (
        ServiceRequest.objects.filter(status=RequestStatus.OPEN, category_id__in=category_ids)
        .filter(area_filter)
        .select_related("category", "customer")
        .annotate(already_offered=Exists(already_offered))  # drives the "Offer submitted" badge
        .order_by("-id")
    )