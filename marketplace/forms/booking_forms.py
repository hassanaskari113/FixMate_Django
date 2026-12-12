from django import forms


class CancelBookingForm(forms.Form):
    reason = forms.CharField(
        label="Reason for cancelling",
        widget=forms.Textarea(attrs={"rows": 4}),
        error_messages={"required": "Please give a reason for the cancellation."},
    )

    def clean_reason(self):
        reason = self.cleaned_data["reason"].strip()
        if not reason:
            raise forms.ValidationError("Please give a reason for the cancellation.")
        return reason