from django import forms

from accounts.validators import check_image


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True  # lets one input send several files


class MultipleImageField(forms.ImageField):
    """ImageField that accepts several files. Each one gets the same checks as a single image."""
    widget = MultipleFileInput

    def __init__(self, *args, max_mb=5, max_files=5, **kwargs):
        self.max_mb = max_mb
        self.max_files = max_files
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        if not data:
            if self.required:
                raise forms.ValidationError(self.error_messages["required"], code="required")
            return []
        files = data if isinstance(data, (list, tuple)) else [data]
        if len(files) > self.max_files:
            raise forms.ValidationError(f"You can upload at most {self.max_files} images.")
        cleaned = []
        for f in files:
            f = super().clean(f, initial)      # Pillow confirms it is a real image
            cleaned.append(check_image(f, self.max_mb))  # type, size, UUID name
        return cleaned