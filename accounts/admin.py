from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import FilteredSelectMultiple
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from catalog.models import Service, ServiceArea

from .forms import AreaChoiceField, ServiceChoiceField
from .models import ProviderProfile, User, VerificationStatus


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "account_type", "phone_number", "is_staff")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("username", "email", "phone_number")
    # add our extra fields to the built-in user forms
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("FixMate", {"fields": ("role", "phone_number", "profile_picture")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("FixMate", {"fields": ("email", "role", "phone_number")}),
    )

    @admin.display(description="Account type", ordering="role")
    def account_type(self, obj):
        # staff are admins no matter what the role field says
        if obj.is_staff or obj.is_superuser:
            return "Admin"
        return obj.get_role_display()  # Customer or Provider


class ProviderProfileAdminForm(forms.ModelForm):
    """Same readable labels as the provider form, but with the admin's two-box widget."""
    services = ServiceChoiceField(
        queryset=Service.objects.select_related("category").order_by("category__name", "name"),
        widget=FilteredSelectMultiple("services", is_stacked=False),
    )
    service_areas = AreaChoiceField(
        queryset=ServiceArea.objects.order_by("name"),
        widget=FilteredSelectMultiple("service areas", is_stacked=False),
    )

    class Meta:
        model = ProviderProfile
        fields = "__all__"


@admin.register(ProviderProfile)
class ProviderProfileAdmin(admin.ModelAdmin):
    form = ProviderProfileAdminForm
    list_display = ("user", "experience", "verification_status", "created_at")
    list_filter = ("verification_status",)
    search_fields = ("user__username", "user__email")
    actions = ("approve_providers", "reject_providers")

    @admin.action(description="Approve selected providers")
    def approve_providers(self, request, queryset):
        count = queryset.update(verification_status=VerificationStatus.APPROVED)
        self.message_user(request, f"{count} provider(s) approved.")

    @admin.action(description="Reject selected providers")
    def reject_providers(self, request, queryset):
        count = queryset.update(verification_status=VerificationStatus.REJECTED)
        self.message_user(request, f"{count} provider(s) rejected.")