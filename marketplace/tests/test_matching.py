from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import ProviderProfile, User
from catalog.models import Service, ServiceArea, ServiceCategory
from marketplace.models import RequestStatus, ServiceRequest
from marketplace.services.matching import matching_requests_for

PW = "Str0ng!pass99"


class MatchingTests(TestCase):
    def setUp(self):
        self.plumb = ServiceCategory.objects.create(name="Plumbing")
        self.elec = ServiceCategory.objects.create(name="Electrical")
        svc = Service.objects.create(name="Pipe repair", category=self.plumb)
        gulberg = ServiceArea.objects.create(name="Gulberg")
        self.cust = User.objects.create_user("c1", password=PW, role="C")
        self.puser = User.objects.create_user("p1", password=PW, role="P")
        self.prov = ProviderProfile.objects.create(user=self.puser, experience=2, verification_status="A")
        self.prov.services.add(svc)
        self.prov.service_areas.add(gulberg)

    def req(self, cat=None, location="House 1, GULBERG, Lahore", status=RequestStatus.OPEN):
        return ServiceRequest.objects.create(
            customer=self.cust, description="x", min_budget=1, max_budget=2,
            urgency=timezone.now() + timedelta(days=1), category=cat or self.plumb,
            location=location, status=status)

    def test_matching_request_visible_case_insensitive(self):
        r = self.req()
        self.assertEqual(list(matching_requests_for(self.prov)), [r])

    def test_hidden_cases(self):
        self.req(cat=self.elec)                    # wrong category
        self.req(location="DHA Phase 5")           # wrong area
        self.req(status=RequestStatus.CLOSED)      # not open
        self.req(status=RequestStatus.EXPIRED)
        self.assertEqual(matching_requests_for(self.prov).count(), 0)

    def test_pending_provider_sees_nothing(self):
        self.req()
        self.prov.verification_status = "P"
        self.prov.save()
        self.assertEqual(matching_requests_for(self.prov).count(), 0)

    def test_views_for_approved_provider(self):
        r = self.req()
        other = self.req(cat=self.elec)
        self.client.force_login(self.puser)
        self.assertContains(self.client.get(reverse("matching_requests")), "Plumbing")
        self.assertEqual(self.client.get(reverse("matching_request_detail", args=[r.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("matching_request_detail", args=[other.pk])).status_code, 404)