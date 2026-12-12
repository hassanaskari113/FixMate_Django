from django.conf import settings
from django.db import models


# ---------- Service request ----------
class RequestStatus(models.TextChoices):
    OPEN = "O", "Open"
    CLOSED = "C", "Closed"
    EXPIRED = "E", "Expired"


class ServiceRequest(models.Model):
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="service_requests"
    )
    description = models.TextField()
    min_budget = models.DecimalField(max_digits=7, decimal_places=2)
    max_budget = models.DecimalField(max_digits=7, decimal_places=2)
    urgency = models.DateTimeField()
    category = models.ForeignKey(
        "catalog.ServiceCategory", on_delete=models.CASCADE, related_name="service_requests"
    )
    status = models.CharField(
        max_length=1, choices=RequestStatus.choices, default=RequestStatus.OPEN
    )
    created_at = models.DateTimeField(auto_now_add=True)
    location = models.TextField()

    class Meta:
        ordering = ("id",)

    def __str__(self):
        return f"Request #{self.pk} - {self.category.name} ({self.customer.username})"


class RequestImage(models.Model):
    image = models.ImageField(upload_to="request_images/")
    request = models.ForeignKey(
        ServiceRequest, on_delete=models.CASCADE, related_name="request_images"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image #{self.pk} for request #{self.request_id}"


# ---------- Offer ----------
class OfferStatus(models.TextChoices):
    PENDING = "P", "Pending"
    ACCEPTED = "A", "Accepted"
    REJECTED = "R", "Rejected"
    EXPIRED = "E", "Expired"


class Offer(models.Model):
    service_request = models.ForeignKey(
        ServiceRequest, on_delete=models.CASCADE, related_name="offers"
    )
    service_provider = models.ForeignKey(
        "accounts.ProviderProfile", on_delete=models.CASCADE, related_name="offers"
    )
    price = models.DecimalField(max_digits=7, decimal_places=2)
    arrival_time = models.DateTimeField()
    status = models.CharField(
        max_length=1, choices=OfferStatus.choices, default=OfferStatus.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = (
            models.CheckConstraint(
                condition=models.Q(price__gt=0), name="positive_price"
            ),
            models.UniqueConstraint(
                fields=("service_request", "service_provider"),
                name="one_offer_per_request",
            ),
        )
        ordering = ("id",)

    def __str__(self):
        return f"Offer #{self.pk} by {self.service_provider.user.username} on request #{self.service_request_id}"


# ---------- Booking ----------
class BookingStatus(models.TextChoices):
    CONFIRMED = "CONF", "Confirmed"
    COMPLETED = "COMP", "Completed"
    CANCELLED = "CANC", "Cancelled"


class Booking(models.Model):
    offer = models.OneToOneField(Offer, on_delete=models.CASCADE, related_name="booking")
    scheduled_time = models.DateTimeField()
    final_price = models.DecimalField(max_digits=7, decimal_places=2)
    status = models.CharField(
        max_length=4, choices=BookingStatus.choices, default=BookingStatus.CONFIRMED
    )
    created_at = models.DateTimeField(auto_now_add=True)
    cancellation_reason = models.TextField(blank=True)

    class Meta:
        constraints = (
            models.CheckConstraint(
                condition=models.Q(final_price__gt=0), name="positive_final_price"
            ),
        )
        ordering = ("id",)

    def __str__(self):
        return f"Booking #{self.pk} (offer #{self.offer_id})"


# ---------- Review ----------
class Review(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="review")
    text = models.TextField()
    rating = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = (
            models.CheckConstraint(
                condition=models.Q(rating__gte=1) & models.Q(rating__lte=5),
                name="rating_between_1_and_5",
            ),
        )
        ordering = ("id",)

    def __str__(self):
        return f"Review #{self.pk} - {self.rating}/5 for booking #{self.booking_id}"


class ReviewImage(models.Model):
    image = models.ImageField(upload_to="review_images/")
    review = models.ForeignKey(
        Review, on_delete=models.CASCADE, related_name="review_images"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image #{self.pk} for review #{self.review_id}"