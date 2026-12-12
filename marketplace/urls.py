from django.urls import path
from .views import booking_views, dashboard_views, offer_views, request_views, review_views

urlpatterns = [
    # dashboards
    path("customer/dashboard/", dashboard_views.CustomerDashboardView.as_view(), name="customer_dashboard"),
    path("provider/dashboard/", dashboard_views.ProviderDashboardView.as_view(), name="provider_dashboard"),
    # customer requests
    path("customer/requests/new/", request_views.RequestCreateView.as_view(), name="request_create"),
    path("customer/requests/", request_views.MyRequestsListView.as_view(), name="my_requests"),
    path("customer/requests/<int:pk>/", request_views.RequestDetailView.as_view(), name="request_detail"),
    # provider: matching requests
    path("provider/requests/", offer_views.MatchingRequestsListView.as_view(), name="matching_requests"),
    path("provider/requests/<int:pk>/", offer_views.MatchingRequestDetailView.as_view(), name="matching_request_detail"),
    # provider: offers
    path("provider/requests/<int:pk>/offer/", offer_views.OfferCreateView.as_view(), name="offer_create"),
    path("provider/offers/", offer_views.MyOffersListView.as_view(), name="my_offers"),
    # customer: act on offers
    path("customer/offers/<int:pk>/reject/", offer_views.OfferRejectView.as_view(), name="offer_reject"),
    path("customer/offers/<int:pk>/accept/", offer_views.OfferAcceptView.as_view(), name="offer_accept"),
    # bookings (both roles)
    path("bookings/<int:pk>/", booking_views.BookingDetailView.as_view(), name="booking_detail"),
    path("bookings/<int:pk>/cancel/", booking_views.BookingCancelView.as_view(), name="booking_cancel"),
    path("bookings/<int:pk>/complete/", booking_views.BookingCompleteView.as_view(), name="booking_complete"),
    path("customer/bookings/", booking_views.CustomerBookingsListView.as_view(), name="customer_bookings"),
    path("provider/bookings/", booking_views.ProviderBookingsListView.as_view(), name="provider_bookings"),
    # reviews and provider pages
    path("bookings/<int:pk>/review/", review_views.ReviewCreateView.as_view(), name="review_create"),
    path("providers/<int:pk>/", review_views.ProviderDetailView.as_view(), name="provider_detail"),
    # staff statistics
    path("dashboard/stats/", dashboard_views.StaffStatsView.as_view(), name="staff_stats"),
]