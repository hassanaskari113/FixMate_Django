from django.contrib import messages
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import DetailView, FormView

from accounts.mixins import CustomerOrProviderRequiredMixin, CustomerRequiredMixin
from accounts.models import ProviderProfile, VerificationStatus

from ..forms.review_forms import ReviewForm
from ..models import BookingStatus, Review
from ..services.bookings import bookings_for_user
from ..services.reviews import ReviewError, create_review, rating_summary, reviews_for_provider


class ReviewCreateView(CustomerRequiredMixin, FormView):
    """The customer reviews one completed booking. The rules live in create_review()."""
    form_class = ReviewForm
    template_name = "marketplace/review_form.html"

    def get_booking(self):
        if not hasattr(self, "_booking"):
            # participants only, and then the customer check below: anyone else gets a 404
            booking = get_object_or_404(bookings_for_user(self.request.user), pk=self.kwargs["pk"])
            if booking.offer.service_request.customer_id != self.request.user.pk:
                raise Http404
            self._booking = booking
        return self._booking

    def get(self, request, *args, **kwargs):
        booking = self.get_booking()
        if booking.status != BookingStatus.COMPLETED:
            messages.error(request, "You can only review a completed booking.")
            return redirect("booking_detail", pk=booking.pk)
        if Review.objects.filter(booking=booking).exists():
            messages.info(request, "You have already reviewed this booking.")
            return redirect("booking_detail", pk=booking.pk)
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["booking"] = self.get_booking()
        return context

    def get_success_url(self):
        return reverse("booking_detail", args=[self.get_booking().pk])

    def form_valid(self, form):
        try:
            create_review(
                self.request.user, self.get_booking().pk,
                form.cleaned_data["rating"], form.cleaned_data["text"], form.cleaned_data["images"],
            )
        except ReviewError as error:
            messages.error(self.request, str(error))
            return redirect("booking_detail", pk=self.get_booking().pk)
        messages.success(self.request, "Thank you! Your review has been posted.")
        return super().form_valid(form)


class ProviderDetailView(CustomerOrProviderRequiredMixin, DetailView):
    """Public-style provider page: bio, services, areas, rating and reviews."""
    template_name = "marketplace/provider_detail.html"
    context_object_name = "provider"

    def get_queryset(self):
        # only approved providers are listed; a provider may always open their own page
        return ProviderProfile.objects.filter(
            Q(verification_status=VerificationStatus.APPROVED) | Q(user=self.request.user)
        ).select_related("user").prefetch_related("services", "service_areas")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["summary"] = rating_summary(self.object)
        context["reviews"] = reviews_for_provider(self.object)[:20]
        return context