import tempfile
from datetime import timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.models import User
from catalog.models import ServiceCategory
from marketplace.models import RequestImage, RequestStatus, ServiceRequest

PW = "Str0ng!pass99"
TMP_MEDIA = tempfile.mkdtemp()  # test uploads go to a temp folder, not your real media/


def make_image(name="a.png"):
    buf = BytesIO()
    Image.new("RGB", (10, 10), "red").save(buf, "PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


def when(days=2):
    return (timezone.localtime() + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M")


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class RequestTests(TestCase):
    def setUp(self):
        self.cat = ServiceCategory.objects.create(name="Plumbing")
        self.c1 = User.objects.create_user("c1", password=PW, role="C")
        self.c2 = User.objects.create_user("c2", password=PW, role="C")
        self.client.force_login(self.c1)

    def data(self, **extra):
        d = {"category": self.cat.pk, "description": "Leaking tap", "min_budget": "500",
             "max_budget": "1500", "urgency": when(), "location": "Gulberg, Lahore"}
        d.update(extra)
        return d

    def test_create_with_multiple_images(self):
        r = self.client.post(reverse("request_create"),
                             self.data(images=[make_image("a.png"), make_image("b.png")]))
        self.assertRedirects(r, reverse("my_requests"))
        sr = ServiceRequest.objects.get()
        self.assertEqual(sr.customer, self.c1)
        self.assertEqual(sr.status, RequestStatus.OPEN)
        self.assertEqual(RequestImage.objects.filter(request=sr).count(), 2)

    def test_min_greater_than_max_rejected(self):
        r = self.client.post(reverse("request_create"), self.data(min_budget="900", max_budget="100"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ServiceRequest.objects.count(), 0)

    def test_past_urgency_rejected(self):
        r = self.client.post(reverse("request_create"), self.data(urgency=when(-1)))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ServiceRequest.objects.count(), 0)

    def test_non_image_rejected(self):
        bad = SimpleUploadedFile("x.png", b"not an image", content_type="image/png")
        r = self.client.post(reverse("request_create"), self.data(images=[bad]))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(ServiceRequest.objects.count(), 0)

    def test_other_customers_request_is_404(self):
        sr = ServiceRequest.objects.create(
            customer=self.c2, description="x", min_budget=1, max_budget=2,
            urgency=timezone.now() + timedelta(days=1), category=self.cat, location="Gulberg")
        self.assertEqual(self.client.get(reverse("request_detail", args=[sr.pk])).status_code, 404)

    def test_provider_cannot_create_request(self):
        User.objects.create_user("p1", password=PW, role="P")
        self.client.login(username="p1", password=PW)
        self.assertEqual(self.client.get(reverse("request_create")).status_code, 403)

    def test_expire_action(self):
        sr = ServiceRequest.objects.create(
            customer=self.c1, description="x", min_budget=1, max_budget=2,
            urgency=timezone.now() + timedelta(days=1), category=self.cat, location="Gulberg")
        admin = User.objects.create_superuser("boss", "b@x.com", PW)
        self.client.force_login(admin)
        self.client.post(reverse("admin:marketplace_servicerequest_changelist"),
                         {"action": "expire_requests", "_selected_action": [sr.pk]})
        sr.refresh_from_db()
        self.assertEqual(sr.status, RequestStatus.EXPIRED)