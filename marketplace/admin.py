from django.contrib import admin

from .models import (
    Booking, Offer, RequestImage, RequestStatus, Review, ReviewImage, ServiceRequest,
)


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
        # only Open requests can expire; Closed ones already have a booking
        count = queryset.filter(status=RequestStatus.OPEN).update(status=RequestStatus.EXPIRED)
        self.message_user(request, f"{count} request(s) expired.")


@admin.register(RequestImage)
class RequestImageAdmin(admin.ModelAdmin):
    list_display = ("id", "request", "created_at")
    search_fields = ("request__description",)


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ("id", "service_request", "service_provider", "price", "status")
    list_filter = ("status",)
    search_fields = ("service_provider__user__username",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "offer", "scheduled_time", "final_price", "status")
    list_filter = ("status",)
    search_fields = ("offer__service_provider__user__username",)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "booking", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("text",)


@admin.register(ReviewImage)
class ReviewImageAdmin(admin.ModelAdmin):
    list_display = ("id", "review", "created_at")