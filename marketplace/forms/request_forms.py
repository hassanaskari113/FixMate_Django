from django import forms
from django.utils import timezone

from accounts.validators import REQUEST_MAX_MB

from ..models import RequestImage, ServiceRequest
from .fields import MultipleImageField


class ServiceRequestForm(forms.ModelForm):
    images = MultipleImageField(
        required=False, max_mb=REQUEST_MAX_MB, max_files=5,
        help_text="Optional. Up to 5 images (JPG, PNG or WEBP, 5 MB each).",
    )

    class Meta:
        model = ServiceRequest
        fields = ("category", "description", "min_budget", "max_budget", "urgency", "location")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "location": forms.Textarea(attrs={"rows": 2, "placeholder": "e.g. House 12, Street 5, Gulberg, Lahore"}),
            "urgency": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }
        labels = {"urgency": "Needed by (date and time)", "min_budget": "Minimum budget", "max_budget": "Maximum budget"}
        help_texts = {"location": "Include your area name (e.g. Gulberg, DHA) so nearby providers can find your request."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["images"].widget.attrs["data-preview"] = "true"  # picked up by image_preview.js

    def clean_urgency(self):
        urgency = self.cleaned_data["urgency"]
        if urgency <= timezone.now():
            raise forms.ValidationError("The date and time must be in the future.")
        return urgency

    def clean_min_budget(self):
        value = self.cleaned_data["min_budget"]
        if value <= 0:
            raise forms.ValidationError("Budget must be greater than zero.")
        return value

    def clean(self):
        cleaned = super().clean()
        low, high = cleaned.get("min_budget"), cleaned.get("max_budget")
        if low is not None and high is not None and low > high:
            self.add_error("max_budget", "Maximum budget must not be lower than the minimum budget.")
        return cleaned

    def save(self, commit=True):
        service_request = super().save(commit)
        if commit:  # attach every uploaded image to the new request
            for image in self.cleaned_data["images"]:
                RequestImage.objects.create(request=service_request, image=image)
        return service_request