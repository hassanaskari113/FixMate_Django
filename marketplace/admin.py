from django.contrib import admin

from .models import (
    Booking, Offer, RequestImage, Review, ReviewImage, ServiceRequest,
)
from .services.offers import expire_requests


class RequestImageInline(admin.TabularInline):
    model = RequestImage
    extra = 0


@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "category", "status", "urgency")
    list_filter = ("status", "category")
    search_fields = ("description", "location", "customer__username")
    inlines = (RequestImageInline,)
    actions = ("expire_requests",)

    @admin.action(description="Expire selected requests")
    def expire_requests(self, request, queryset):
        # Open requests expire together with their Pending offers (see services/offers.py)
        count = expire_requests(queryset)
        self.message_user(request, f"{count} request(s) expired.")


@admin.register(RequestImage)
class RequestImageAdmin(admin.ModelAdmin):
    list_display = ("id", "request", "created_at")
    search_fields = ("request__description",)


class ViewOnlyAdmin(admin.ModelAdmin):
    """Offers and bookings follow strict rules (accept, cancel...), so staff can look but not edit."""
    list_select_related = True

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Offer)
class OfferAdmin(ViewOnlyAdmin):
    list_display = ("id", "service_request", "service_provider", "price", "arrival_time", "status")
    list_filter = ("status",)
    search_fields = ("service_provider__user__username",)


@admin.register(Booking)
class BookingAdmin(ViewOnlyAdmin):
    list_display = ("id", "offer", "scheduled_time", "final_price", "status")
    list_filter = ("status",)
    search_fields = ("offer__service_provider__user__username",)


class ReviewImageInline(admin.TabularInline):
    model = ReviewImage
    extra = 0


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "booking", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("text",)
    inlines = (ReviewImageInline,)


@admin.register(ReviewImage)
class ReviewImageAdmin(admin.ModelAdmin):
    list_display = ("id", "review", "created_at")