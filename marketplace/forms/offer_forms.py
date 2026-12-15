from django import forms
from django.utils import timezone

from ..services.offers import OfferError, check_can_offer


class OfferForm(forms.Form):
    price = forms.DecimalField(max_digits=7, decimal_places=2, label="Your price")
    arrival_time = forms.DateTimeField(
        label="Arrival time",
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        help_text="When you can arrive to do the job.",
    )

    def __init__(self, *args, provider, service_request, **kwargs):
        super().__init__(*args, **kwargs)
        self.provider = provider
        self.service_request = service_request

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price <= 0:
            raise forms.ValidationError("Price must be greater than zero.")
        req = self.service_request
        if not (req.min_budget <= price <= req.max_budget):
            raise forms.ValidationError(
                f"Your price must be between {req.min_budget} and {req.max_budget}."
            )
        return price

    def clean_arrival_time(self):
        arrival = self.cleaned_data["arrival_time"]
        if arrival <= timezone.now():
            raise forms.ValidationError("Arrival time must be in the future.")
        return arrival

    def clean(self):
        cleaned = super().clean()
        try:  # approved? open? already offered? (the DB constraint backs this up)
            check_can_offer(self.provider, self.service_request)
        except OfferError as error:
            raise forms.ValidationError(str(error))
        return cleaned