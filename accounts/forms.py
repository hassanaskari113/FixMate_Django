from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from catalog.models import Service, ServiceArea

from .models import ProviderProfile, User
from .validators import PROFILE_MAX_MB, check_image


class UserFieldsCleanMixin:
    """Shared cleaning for phone number and profile picture."""

    def clean_phone_number(self):
        # phone_number is unique + nullable: save empty input as NULL, never ""
        return self.cleaned_data.get("phone_number") or None

    def clean_profile_picture(self):
        picture = self.cleaned_data.get("profile_picture")
        if picture:
            picture = check_image(picture, PROFILE_MAX_MB)
        return picture

    def _mark_picture_for_preview(self):
        self.fields["profile_picture"].widget.attrs["data-preview"] = "true"


class RegisterForm(UserFieldsCleanMixin, UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "phone_number", "role", "profile_picture")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._mark_picture_for_preview()


class LoginForm(AuthenticationForm):
    """Django's AuthenticationForm checks username/password via authenticate()."""


class ProfileForm(UserFieldsCleanMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone_number", "profile_picture")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._mark_picture_for_preview()


# ---------- Phase 2: provider profile ----------
class ServiceChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.name} ({obj.category.name})"  # show the category next to each service


class AreaChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return obj.name  # show the area name instead of "ServiceArea object (5)"


class ProviderProfileForm(forms.ModelForm):
    services = ServiceChoiceField(
        queryset=Service.objects.select_related("category").order_by("category__name", "name"),
        widget=forms.CheckboxSelectMultiple,
        help_text="Choose every service you offer.",
    )
    service_areas = AreaChoiceField(
        queryset=ServiceArea.objects.order_by("name"),
        widget=forms.CheckboxSelectMultiple,
        help_text="Choose every area you travel to.",
    )

    class Meta:
        model = ProviderProfile
        fields = ("bio", "experience", "services", "service_areas")
        widgets = {"bio": forms.Textarea(attrs={"rows": 4})}
        labels = {"experience": "Years of experience"}