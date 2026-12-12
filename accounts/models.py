from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class RoleStatus(models.TextChoices):
    CUSTOMER = "C", "Customer"
    PROVIDER = "P", "Provider"


class User(AbstractUser):
    profile_picture = models.ImageField(upload_to="users/", blank=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    phone_number = models.CharField(max_length=20, unique=True, blank=True, null=True)
    role = models.CharField(
        max_length=1, choices=RoleStatus.choices, default=RoleStatus.CUSTOMER
    )

    class Meta:
        ordering = ("id",)


class VerificationStatus(models.TextChoices):
    PENDING = "P", "Pending"
    APPROVED = "A", "Approved"
    REJECTED = "R", "Rejected"


class ProviderProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="provider_profile"
    )
    bio = models.TextField(blank=True)
    experience = models.PositiveIntegerField()
    verification_status = models.CharField(
        max_length=1,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )
    # "app.Model" strings refer to models in another app without importing them
    services = models.ManyToManyField("catalog.Service", related_name="providers")
    service_areas = models.ManyToManyField("catalog.ServiceArea", related_name="providers")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("id",)

    def __str__(self):
        return f"Provider: {self.user.username}"