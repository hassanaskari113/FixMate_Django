"""Small factory functions shared by the marketplace tests."""
import io
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from accounts.models import ProviderProfile, RoleStatus, User, VerificationStatus
from catalog.models import Service, ServiceArea, ServiceCategory
from marketplace.models import ServiceRequest

PASSWORD = "Str0ng!pass99"


def make_image(name="photo.png", size=(10, 10)):
    buffer = io.BytesIO()
    Image.new("RGB", size, "red").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


def make_customer(username="cust"):
    return User.objects.create_user(username, f"{username}@x.com", PASSWORD, role=RoleStatus.CUSTOMER)


def make_provider(username="prov", status=VerificationStatus.APPROVED, services=(), areas=()):
    user = User.objects.create_user(username, f"{username}@x.com", PASSWORD, role=RoleStatus.PROVIDER)
    profile = ProviderProfile.objects.create(user=user, experience=3, verification_status=status)
    profile.services.set(services)
    profile.service_areas.set(areas)
    return profile


def make_catalog():
    plumbing = ServiceCategory.objects.create(name="Plumbing")
    electrical = ServiceCategory.objects.create(name="Electrical")
    pipe = Service.objects.create(name="Pipe Repair", category=plumbing)
    wiring = Service.objects.create(name="Wiring", category=electrical)
    gulberg = ServiceArea.objects.create(name="Gulberg")
    dha = ServiceArea.objects.create(name="DHA")
    return plumbing, electrical, pipe, wiring, gulberg, dha


def make_request(customer, category, location="House 1, Gulberg, Lahore", **extra):
    data = dict(description="Fix it", min_budget=100, max_budget=500,
                urgency=timezone.now() + timedelta(days=2), location=location)
    data.update(extra)
    return ServiceRequest.objects.create(customer=customer, category=category, **data)