from django import forms

from accounts.validators import REQUEST_MAX_MB

from .fields import MultipleImageField


class ReviewForm(forms.Form):
    rating = forms.TypedChoiceField(
        label="Rating",
        choices=[(5, "5 - Excellent"), (4, "4 - Good"), (3, "3 - Okay"), (2, "2 - Poor"), (1, "1 - Terrible")],
        coerce=int,  # the choice arrives as text; the service wants a number
        widget=forms.RadioSelect,
        error_messages={"required": "Please choose a rating from 1 to 5."},
    )
    text = forms.CharField(
        label="Your review",
        widget=forms.Textarea(attrs={"rows": 4}),
        error_messages={"required": "Please write a few words about the job."},
    )
    images = MultipleImageField(
        required=False, max_mb=REQUEST_MAX_MB, max_files=5,
        help_text="Optional. Up to 5 images (JPG, PNG or WEBP, 5 MB each).",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["images"].widget.attrs["data-preview"] = "true"  # image_preview.js

    def clean_text(self):
        text = self.cleaned_data["text"].strip()
        if not text:
            raise forms.ValidationError("Please write a few words about the job.")
        return text
