"""Admin configuration for verified Clinic and SavedContact records."""

from django.contrib import admin

from .models import Clinic, SavedContact


@admin.register(Clinic)
class ClinicAdmin(admin.ModelAdmin):
    list_display = ("name", "clinic_type", "address", "is_verified_phc")
    list_filter = ("clinic_type", "is_verified_phc")
    search_fields = ("name", "address", "phone")


@admin.register(SavedContact)
class SavedContactAdmin(admin.ModelAdmin):
    list_display = ("name", "role", "phone", "parent", "created_at")
    list_filter = ("role", "created_at")
    search_fields = ("name", "phone", "address", "parent__email")
