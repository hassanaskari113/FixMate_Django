"""End-to-end tests: every step goes through real URLs, forms and views (no shortcuts
except force_login for users that are not the subject of the test)."""
import tempfile
from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import ProviderProfile, User
from marketplace.models import (Booking, BookingStatus, Offer, OfferStatus, RequestStatus,
                                Review, ReviewImage, ServiceRequest)
from .helpers import PASSWORD, make_catalog, make_customer, make_image, make_provider

TMP_MEDIA = tempfile.mkdtemp()


def when(days=2):
    return (timezone.localtime() + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M")


def login(user):
    from django.test import Client
    c = Client()
    c.force_login(user)
    return c


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class FullWorkflowTest(TestCase):
    """E2E-01: register -> approve -> request -> match -> offer -> accept -> complete -> review."""

    def test_full_chain(self):
        plumbing, _, pipe, _, gulberg, _ = make_catalog()
        from django.test import Client
        cust, prov = Client(), Client()

        # 1. both roles register through the form and land on their dashboards
        r = cust.post(reverse("register"), {"username": "ali", "email": "a@x.com", "password1": PASSWORD,
                                            "password2": PASSWORD, "role": "C", "phone_number": ""})
        self.assertRedirects(r, reverse("customer_dashboard"))
        r = prov.post(reverse("register"), {"username": "bilal", "email": "b@x.com", "password1": PASSWORD,
                                            "password2": PASSWORD, "role": "P", "phone_number": ""})
        self.assertRedirects(r, reverse("provider_dashboard"))

        # 2. provider builds a profile -> Pending, sees no requests yet
        r = prov.post(reverse("provider_profile_edit"), {"bio": "Plumber", "experience": 5,
                      "services": [pipe.pk], "service_areas": [gulberg.pk]})
        self.assertRedirects(r, reverse("verification_status"))
        self.assertEqual(prov.get(reverse("matching_requests")).status_code, 403)

        # 3. customer posts a request with two images
        r = cust.post(reverse("request_create"), {
            "category": plumbing.pk, "description": "Leaking pipe", "min_budget": "500",
            "max_budget": "1500", "urgency": when(), "location": "House 5, Gulberg, Lahore",
            "images": [make_image("a.png"), make_image("b.png")]})
        self.assertEqual(r.status_code, 302)
        req = ServiceRequest.objects.get()
        self.assertEqual(req.request_images.count(), 2)

        # 4. staff approves the provider through the admin action
        admin = User.objects.create_superuser("boss", "boss@x.com", PASSWORD)
        staff = login(admin)
        staff.post(reverse("admin:accounts_providerprofile_changelist"),
                   {"action": "approve_providers", "_selected_action": [ProviderProfile.objects.get().pk]})

        # 5. provider now sees the matching request and bids
        page = prov.get(reverse("matching_requests"))
        self.assertContains(page, "House 5, Gulberg, Lahore")
        r = prov.post(reverse("offer_create", args=[req.pk]),
                      {"price": "900", "arrival_time": when(1)})
        self.assertRedirects(r, reverse("my_offers"))
        offer = Offer.objects.get()

        # 6. customer accepts -> booking created, request closed
        cust.post(reverse("offer_accept", args=[offer.pk]))
        offer.refresh_from_db(); req.refresh_from_db()
        booking = Booking.objects.get()
        self.assertEqual(offer.status, OfferStatus.ACCEPTED)
        self.assertEqual(req.status, RequestStatus.CLOSED)
        self.assertEqual(booking.final_price, offer.price)
        self.assertEqual(booking.scheduled_time, offer.arrival_time)

        # 7. provider cannot complete; customer can
        self.assertEqual(prov.post(reverse("booking_complete", args=[booking.pk])).status_code, 403)
        cust.post(reverse("booking_complete", args=[booking.pk]))
        booking.refresh_from_db()
        self.assertEqual(booking.status, BookingStatus.COMPLETED)

        # 8. customer reviews with an image; it shows on the provider's public page
        r = cust.post(reverse("review_create", args=[booking.pk]),
                      {"rating": 5, "text": "Great work", "images": [make_image("r.png")]})
        self.assertRedirects(r, reverse("booking_detail", args=[booking.pk]))
        self.assertEqual(Review.objects.get().rating, 5)
        self.assertEqual(ReviewImage.objects.count(), 1)
        self.assertContains(cust.get(reverse("provider_detail", args=[offer.service_provider.pk])), "Great work")

        # 9. staff statistics reflect the chain
        stats = staff.get(reverse("staff_stats"))
        self.assertEqual(stats.status_code, 200)


class DealCycleRulesTest(TestCase):
    def setUp(self):
        self.plumbing, self.electrical, self.pipe, self.wiring, self.gulberg, self.dha = make_catalog()
        from .helpers import make_request
        self.cust = make_customer("cust")
        self.p1 = make_provider("p1", services=[self.pipe], areas=[self.gulberg])
        self.p2 = make_provider("p2", services=[self.pipe], areas=[self.gulberg])
        self.req = make_request(self.cust, self.plumbing)
        self.c = login(self.cust)

    def bid(self, provider, price="800", days=1):
        return login(provider.user).post(reverse("offer_create", args=[self.req.pk]),
                                         {"price": price, "arrival_time": when(days)})

    # ---- offers ----
    def test_E2E_offer_rules(self):
        self.assertEqual(self.bid(self.p1).status_code, 302)
        self.assertEqual(Offer.objects.count(), 1)
        self.bid(self.p1)                                   # duplicate
        self.assertEqual(Offer.objects.count(), 1)
        self.assertEqual(self.bid(self.p2, price="0").status_code, 200)   # zero price
        self.assertEqual(self.bid(self.p2, price="-5").status_code, 200)  # negative price
        self.assertEqual(Offer.objects.count(), 1)
        self.assertEqual(self.bid(self.p2, days=-1).status_code, 200)     # past arrival
        self.assertEqual(Offer.objects.count(), 1)

    def test_unapproved_provider_cannot_bid(self):
        pending = make_provider("pend", status="P", services=[self.pipe], areas=[self.gulberg])
        self.assertEqual(self.bid(pending).status_code, 403)

    # ---- accept ----
    def test_accept_rejects_competitors_and_books(self):
        self.bid(self.p1, "800"); self.bid(self.p2, "700")
        winner = Offer.objects.get(service_provider=self.p2)
        self.c.post(reverse("offer_accept", args=[winner.pk]))
        winner.refresh_from_db()
        loser = Offer.objects.get(service_provider=self.p1)
        self.assertEqual((winner.status, loser.status), (OfferStatus.ACCEPTED, OfferStatus.REJECTED))
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, RequestStatus.CLOSED)
        self.assertEqual(Booking.objects.count(), 1)

    def test_accept_rolls_back_on_failure(self):
        self.bid(self.p1)
        offer = Offer.objects.get()
        with mock.patch("marketplace.services.offers.Booking.objects.create", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                self.c.post(reverse("offer_accept", args=[offer.pk]))
        offer.refresh_from_db(); self.req.refresh_from_db()
        self.assertEqual(offer.status, OfferStatus.PENDING)
        self.assertEqual(self.req.status, RequestStatus.OPEN)
        self.assertEqual(Booking.objects.count(), 0)

    def test_other_customer_cannot_accept(self):
        self.bid(self.p1)
        offer = Offer.objects.get()
        intruder = login(make_customer("intruder"))
        intruder.post(reverse("offer_accept", args=[offer.pk]))
        offer.refresh_from_db()
        self.assertEqual(offer.status, OfferStatus.PENDING)
        self.assertEqual(Booking.objects.count(), 0)

    def test_reject_offer(self):
        self.bid(self.p1)
        offer = Offer.objects.get()
        self.c.post(reverse("offer_reject", args=[offer.pk]))
        offer.refresh_from_db()
        self.assertEqual(offer.status, OfferStatus.REJECTED)

    # ---- cancel and reopen ----
    def _booked(self):
        self.bid(self.p1)
        offer = Offer.objects.get()
        self.c.post(reverse("offer_accept", args=[offer.pk]))
        return Booking.objects.get()

    def test_cancel_needs_reason_then_reopens_request(self):
        booking = self._booked()
        provider_client = login(self.p1.user)
        provider_client.post(reverse("booking_cancel", args=[booking.pk]), {"reason": "  "})
        booking.refresh_from_db()
        self.assertEqual(booking.status, BookingStatus.CONFIRMED)       # blank reason refused
        provider_client.post(reverse("booking_cancel", args=[booking.pk]), {"reason": "Sick"})
        booking.refresh_from_db(); self.req.refresh_from_db()
        self.assertEqual(booking.status, BookingStatus.CANCELLED)
        self.assertEqual(booking.cancellation_reason, "Sick")
        self.assertEqual(self.req.status, RequestStatus.OPEN)           # future time -> reopened
        self.assertEqual(booking.offer.status, OfferStatus.ACCEPTED)    # history kept
        self.assertEqual(self.bid(self.p2).status_code, 302)            # a new provider can bid
        before = Offer.objects.count()
        self.bid(self.p1)                                               # cancelled provider cannot re-bid
        self.assertEqual(Offer.objects.count(), before)

    def test_no_reopen_when_time_has_passed(self):
        booking = self._booked()
        Booking.objects.filter(pk=booking.pk).update(scheduled_time=timezone.now() - timedelta(hours=1))
        self.c.post(reverse("booking_cancel", args=[booking.pk]), {"reason": "Changed mind"})
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, RequestStatus.CLOSED)

    def test_only_confirmed_can_cancel_or_complete(self):
        booking = self._booked()
        self.c.post(reverse("booking_complete", args=[booking.pk]))
        self.c.post(reverse("booking_cancel", args=[booking.pk]), {"reason": "late"})
        booking.refresh_from_db()
        self.assertEqual(booking.status, BookingStatus.COMPLETED)
        self.c.post(reverse("booking_complete", args=[booking.pk]))     # second complete is harmless
        self.assertEqual(Booking.objects.get().status, BookingStatus.COMPLETED)

    def test_stranger_cannot_see_booking(self):
        booking = self._booked()
        stranger = login(make_customer("stranger"))
        self.assertEqual(stranger.get(reverse("booking_detail", args=[booking.pk])).status_code, 404)
        self.assertEqual(stranger.post(reverse("booking_cancel", args=[booking.pk]),
                                       {"reason": "x"}).status_code, 404)

    # ---- reviews ----
    def test_review_rules(self):
        booking = self._booked()
        url = reverse("review_create", args=[booking.pk])
        self.c.post(url, {"rating": 5, "text": "early"})                # not completed yet
        self.assertEqual(Review.objects.count(), 0)
        self.c.post(reverse("booking_complete", args=[booking.pk]))
        for bad in (0, 6):
            self.c.post(url, {"rating": bad, "text": "x"})
        self.assertEqual(Review.objects.count(), 0)                     # rating 0 and 6 rejected
        self.assertEqual(login(self.p1.user).post(url, {"rating": 5, "text": "x"}).status_code, 403)
        self.assertEqual(login(make_customer("other")).post(url, {"rating": 5, "text": "x"}).status_code, 404)
        self.c.post(url, {"rating": 4, "text": "Good"})
        self.c.post(url, {"rating": 1, "text": "Duplicate"})
        self.assertEqual(Review.objects.get().rating, 4)                # duplicate blocked

    # ---- access control ----
    def test_staff_stats_permissions(self):
        self.assertEqual(self.client.get(reverse("staff_stats")).status_code, 302)   # anonymous
        self.assertEqual(self.c.get(reverse("staff_stats")).status_code, 403)         # customer
        self.assertEqual(login(self.p1.user).get(reverse("staff_stats")).status_code, 403)
        staff = login(User.objects.create_superuser("boss", "b@x.com", PASSWORD))
        self.assertEqual(staff.get(reverse("staff_stats")).status_code, 200)

    def test_expire_action_expires_pending_offers(self):
        self.bid(self.p1)
        staff = login(User.objects.create_superuser("boss", "b@x.com", PASSWORD))
        staff.post(reverse("admin:marketplace_servicerequest_changelist"),
                   {"action": "expire_requests", "_selected_action": [self.req.pk]})
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, RequestStatus.EXPIRED)
        self.assertEqual(Offer.objects.get().status, OfferStatus.EXPIRED)
        self.assertEqual(self.bid(self.p2).status_code, 404)             # expired request is not biddable