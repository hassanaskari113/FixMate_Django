from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import ProviderProfile, User, VerificationStatus


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "role", "phone_number", "is_staff")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("username", "email", "phone_number")
    # add our extra fields to the built-in user forms
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("FixMate", {"fields": ("role", "phone_number", "profile_picture")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("FixMate", {"fields": ("email", "role", "phone_number")}),
    )


@admin.register(ProviderProfile)
class ProviderProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "experience", "verification_status", "created_at")
    list_filter = ("verification_status",)
    search_fields = ("user__username", "user__email")
    filter_horizontal = ("services", "service_areas")
    actions = ("approve_providers", "reject_providers")

    @admin.action(description="Approve selected providers")
    def approve_providers(self, request, queryset):
        count = queryset.update(verification_status=VerificationStatus.APPROVED)
        self.message_user(request, f"{count} provider(s) approved.")

    @admin.action(description="Reject selected providers")
    def reject_providers(self, request, queryset):
        count = queryset.update(verification_status=VerificationStatus.REJECTED)
        self.message_user(request, f"{count} provider(s) rejected.")