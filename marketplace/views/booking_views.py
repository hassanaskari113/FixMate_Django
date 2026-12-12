from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import DetailView, FormView, ListView
from ..models import BookingStatus, Review

from accounts.mixins import (
    CustomerOrProviderRequiredMixin, CustomerRequiredMixin, ProviderRequiredMixin,
)

from ..forms.booking_forms import CancelBookingForm
from ..models import BookingStatus
from ..services.bookings import BookingError, bookings_for_user, cancel_booking, complete_booking


class BookingDetailView(CustomerOrProviderRequiredMixin, DetailView):
    template_name = "marketplace/booking_detail.html"
    context_object_name = "booking"

    def get_object(self, queryset=None):
        # participants only: anyone else gets a 404
        return get_object_or_404(bookings_for_user(self.request.user), pk=self.kwargs["pk"])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        booking = self.object
        context["service_request"] = booking.offer.service_request
        context["is_customer"] = booking.offer.service_request.customer_id == self.request.user.pk
        context["is_confirmed"] = booking.status == BookingStatus.CONFIRMED
        review = Review.objects.filter(booking=booking).prefetch_related("review_images").first()
        context["review"] = review
        # only the customer, only after completion, only once
        context["can_review"] = (
            context["is_customer"] and booking.status == BookingStatus.COMPLETED and review is None
        )
        return context


class BookingCancelView(CustomerOrProviderRequiredMixin, FormView):
    """Asks for a reason, then cancels. The rules themselves live in cancel_booking()."""
    form_class = CancelBookingForm
    template_name = "marketplace/booking_cancel.html"

    def get_booking(self):
        if not hasattr(self, "_booking"):
            self._booking = get_object_or_404(bookings_for_user(self.request.user), pk=self.kwargs["pk"])
        return self._booking

    def get(self, request, *args, **kwargs):
        if self.get_booking().status != BookingStatus.CONFIRMED:
            messages.error(request, "Only confirmed bookings can be cancelled.")
            return redirect("booking_detail", pk=self.get_booking().pk)
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["booking"] = self.get_booking()
        return context

    def get_success_url(self):
        return reverse("booking_detail", args=[self.get_booking().pk])

    def form_valid(self, form):
        try:
            reopened = cancel_booking(self.request.user, self.get_booking().pk, form.cleaned_data["reason"])
        except BookingError as error:
            messages.error(self.request, str(error))
            return redirect("booking_detail", pk=self.get_booking().pk)
        if reopened:
            messages.success(self.request, "Booking cancelled. The request is open again for new offers.")
        else:
            messages.success(self.request, "Booking cancelled.")
        return super().form_valid(form)


class BookingCompleteView(CustomerRequiredMixin, View):
    """POST only. Providers cannot complete a booking: the mixin returns 403 for them."""
    http_method_names = ["post"]

    def post(self, request, pk):
        booking = get_object_or_404(bookings_for_user(request.user), pk=pk)
        try:
            complete_booking(request.user, booking.pk)
            messages.success(request, "Booking marked as completed.")
        except BookingError as error:
            messages.error(request, str(error))
        return redirect("booking_detail", pk=booking.pk)


class CustomerBookingsListView(CustomerRequiredMixin, ListView):
    template_name = "marketplace/booking_list.html"
    context_object_name = "bookings"
    paginate_by = 10

    def get_queryset(self):
        return bookings_for_user(self.request.user).filter(
            offer__service_request__customer=self.request.user
        ).order_by("-id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_customer"] = True
        return context


class ProviderBookingsListView(ProviderRequiredMixin, ListView):
    template_name = "marketplace/booking_list.html"
    context_object_name = "bookings"
    paginate_by = 10

    def get_queryset(self):
        return bookings_for_user(self.request.user).filter(
            offer__service_provider__user=self.request.user
        ).order_by("-id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_customer"] = False
        return context