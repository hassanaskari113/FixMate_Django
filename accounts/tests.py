from django.test import TestCase
from django.urls import reverse

from accounts.models import User

PW = "Str0ng!pass99"


def reg(c, name, role):
    return c.post(reverse("register"), {
        "username": name, "email": f"{name}@x.com", "password1": PW,
        "password2": PW, "role": role, "phone_number": ""})


class Phase1Smoke(TestCase):
    def test_public_pages(self):
        for n in ["home", "about", "categories", "login", "register"]:
            self.assertEqual(self.client.get(reverse(n)).status_code, 200, n)

    def test_register_redirects_and_empty_phone_is_null(self):
        r1 = reg(self.client, "cust1", "C")
        self.assertRedirects(r1, reverse("customer_dashboard"))
        self.client.post(reverse("logout"))
        r2 = reg(self.client, "prov1", "P")
        self.assertRedirects(r2, reverse("provider_dashboard"))
        self.assertEqual(User.objects.filter(phone_number__isnull=True).count(), 2)

    def test_role_guards(self):
        self.assertEqual(self.client.get(reverse("customer_dashboard")).status_code, 302)
        reg(self.client, "cust1", "C")
        self.assertEqual(self.client.get(reverse("customer_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("provider_dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("profile")).status_code, 200)

    def test_login_and_bad_login(self):
        reg(self.client, "cust1", "C")
        self.client.post(reverse("logout"))
        ok = self.client.post(reverse("login"), {"username": "cust1", "password": PW})
        self.assertRedirects(ok, reverse("customer_dashboard"))
        self.client.post(reverse("logout"))
        bad = self.client.post(reverse("login"), {"username": "cust1", "password": "x"})
        self.assertEqual(bad.status_code, 200)



# ---------- Phase 2: provider profile and verification ----------
from catalog.models import Service, ServiceArea, ServiceCategory
from accounts.models import ProviderProfile, VerificationStatus


class ProviderProfileTests(TestCase):
    def setUp(self):
        cat = ServiceCategory.objects.create(name="Plumbing")
        self.service = Service.objects.create(name="Pipe repair", category=cat)
        self.area = ServiceArea.objects.create(name="Gulberg")

    def _provider(self):
        reg(self.client, "prov1", "P")

    def _post_profile(self):
        return self.client.post(reverse("provider_profile_edit"), {
            "bio": "Hi", "experience": 3,
            "services": [self.service.pk], "service_areas": [self.area.pk]})

    def test_create_profile_with_services_and_areas(self):
        self._provider()
        self.assertRedirects(self._post_profile(), reverse("verification_status"))
        p = ProviderProfile.objects.get(user__username="prov1")
        self.assertEqual(p.verification_status, VerificationStatus.PENDING)
        self.assertEqual(list(p.services.all()), [self.service])
        self.assertEqual(list(p.service_areas.all()), [self.area])

    def test_editing_does_not_create_second_profile(self):
        self._provider()
        self._post_profile()
        self._post_profile()
        self.assertEqual(ProviderProfile.objects.count(), 1)

    def test_rejected_provider_goes_back_to_pending_on_edit(self):
        self._provider()
        self._post_profile()
        ProviderProfile.objects.update(verification_status=VerificationStatus.REJECTED)
        self._post_profile()
        self.assertEqual(ProviderProfile.objects.get().verification_status, VerificationStatus.PENDING)

    def test_customer_cannot_open_provider_pages(self):
        reg(self.client, "cust1", "C")
        self.assertEqual(self.client.get(reverse("provider_profile_edit")).status_code, 403)
        self.assertEqual(self.client.get(reverse("verification_status")).status_code, 403)

    def test_unapproved_provider_blocked_from_matching(self):
        self._provider()
        self._post_profile()
        self.assertEqual(self.client.get(reverse("matching_requests")).status_code, 403)

    def test_admin_approve_and_reject_actions(self):
        self._provider()
        self._post_profile()
        admin = User.objects.create_superuser("boss", "b@x.com", PW)
        c = self.client_class()
        c.force_login(admin)
        pk = ProviderProfile.objects.get().pk
        c.post(reverse("admin:accounts_providerprofile_changelist"),
               {"action": "approve_providers", "_selected_action": [pk]})
        self.assertEqual(ProviderProfile.objects.get().verification_status, "A")
        c.post(reverse("admin:accounts_providerprofile_changelist"),
               {"action": "reject_providers", "_selected_action": [pk]})
        self.assertEqual(ProviderProfile.objects.get().verification_status, "R")