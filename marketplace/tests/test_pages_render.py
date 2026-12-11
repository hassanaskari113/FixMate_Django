from django.test import TestCase
from django.urls import reverse

from accounts.models import VerificationStatus

from .helpers import PASSWORD, make_catalog, make_customer, make_provider, make_request


class DashboardRenderTests(TestCase):
    """Dashboards and list pages must render with real data and show the right content."""

    def setUp(self):
        self.plumbing, _, self.pipe, _, self.gulberg, _ = make_catalog()
        self.customer = make_customer()
        self.provider = make_provider(services=[self.pipe], areas=[self.gulberg])
        self.req = make_request(self.customer, self.plumbing, description="Leaking tap")

    def test_customer_dashboard_shows_counts_and_requests(self):
        self.client.login(username="cust", password=PASSWORD)
        r = self.client.get(reverse("customer_dashboard"))
        self.assertEqual((r.context["total_requests"], r.context["open_requests"]), (1, 1))
        self.assertContains(r, "Plumbing")
        self.assertContains(self.client.get(reverse("my_requests")), "Plumbing")

    def test_provider_dashboard_approved_shows_matching(self):
        self.client.login(username="prov", password=PASSWORD)
        r = self.client.get(reverse("provider_dashboard"))
        self.assertEqual(r.context["matching_count"], 1)
        self.assertContains(self.client.get(reverse("matching_requests")), "Plumbing")
        self.assertContains(self.client.get(reverse("matching_request_detail", args=[self.req.pk])), "Leaking tap")

    def test_provider_dashboard_pending_hides_matching(self):
        self.provider.verification_status = VerificationStatus.PENDING
        self.provider.save()
        self.client.login(username="prov", password=PASSWORD)
        r = self.client.get(reverse("provider_dashboard"))
        self.assertNotIn("matching_count", r.context)
        self.assertContains(r, "Pending")
        self.assertContains(self.client.get(reverse("verification_status")), "waiting for admin review")