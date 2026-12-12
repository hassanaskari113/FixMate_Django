from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import DetailView, FormView, ListView

from accounts.mixins import (
    ApprovedProviderRequiredMixin, CustomerRequiredMixin, ProviderRequiredMixin,
)

from ..forms.offer_forms import OfferForm
from ..models import Offer
from ..services.matching import matching_requests_for
from ..services.offers import OfferError, accept_offer, reject_offer, submit_offer


class MatchingRequestsListView(ApprovedProviderRequiredMixin, ListView):
    template_name = "marketplace/matching_requests.html"
    context_object_name = "service_requests"
    paginate_by = 10

    def get_queryset(self):
        return matching_requests_for(self.request.user.provider_profile)


class MatchingRequestDetailView(ApprovedProviderRequiredMixin, DetailView):
    template_name = "marketplace/matching_request_detail.html"
    context_object_name = "service_request"

    def get_object(self, queryset=None):
        # fetching through the matching queryset means a non-matching request is a 404
        return get_object_or_404(
            matching_requests_for(self.request.user.provider_profile), pk=self.kwargs["pk"]
        )


class OfferCreateView(ApprovedProviderRequiredMixin, FormView):
    """A provider bids on one matching request."""
    form_class = OfferForm
    template_name = "marketplace/offer_form.html"
    success_url = reverse_lazy("my_offers")

    def get_service_request(self):
        # same 404 rule as the detail page: only requests that match this provider
        if not hasattr(self, "_service_request"):
            self._service_request = get_object_or_404(
                matching_requests_for(self.request.user.provider_profile), pk=self.kwargs["pk"]
            )
        return self._service_request

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["provider"] = self.request.user.provider_profile
        kwargs["service_request"] = self.get_service_request()
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["service_request"] = self.get_service_request()
        return context

    def form_valid(self, form):
        try:
            submit_offer(
                self.request.user.provider_profile, self.get_service_request(),
                form.cleaned_data["price"], form.cleaned_data["arrival_time"],
            )
        except OfferError as error:  # e.g. someone else's click got there first
            form.add_error(None, str(error))
            return self.form_invalid(form)
        messages.success(self.request, "Your offer has been submitted.")
        return super().form_valid(form)


class MyOffersListView(ProviderRequiredMixin, ListView):
    template_name = "marketplace/my_offers.html"
    context_object_name = "offers"
    paginate_by = 10

    def get_queryset(self):
        return (
            Offer.objects.filter(service_provider__user=self.request.user)  # only my own
            .select_related("service_request__category", "booking")
            .order_by("-id")
        )
class OfferRejectView(CustomerRequiredMixin, View):
    """POST only: the customer rejects one offer on their own request."""
    http_method_names = ["post"]

    def post(self, request, pk):
        # owner check first: someone else's offer is a 404
        offer = get_object_or_404(Offer, pk=pk, service_request__customer=request.user)
        try:
            reject_offer(request.user, offer.pk)
            messages.success(request, "Offer rejected.")
        except OfferError as error:
            messages.error(request, str(error))
        return redirect("request_detail", pk=offer.service_request_id)

class OfferAcceptView(CustomerRequiredMixin, View):
    """POST only: accepting an offer creates the booking (all work is in accept_offer)."""
    http_method_names = ["post"]

    def post(self, request, pk):
        offer = get_object_or_404(Offer, pk=pk, service_request__customer=request.user)
        try:
            booking = accept_offer(request.user, offer.pk)
        except OfferError as error:
            messages.error(request, str(error))
            return redirect("request_detail", pk=offer.service_request_id)
        messages.success(request, "Offer accepted. Your booking is confirmed.")
        return redirect("booking_detail", pk=booking.pk)