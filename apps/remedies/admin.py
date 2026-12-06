"""Admin configuration for Remedy."""

from django.contrib import admin

from .models import Remedy


@admin.register(Remedy)
class RemedyAdmin(admin.ModelAdmin):
    list_display = ("problem", "age_warning")
    list_filter = ("age_warning",)
    search_fields = ("problem", "symptoms", "ingredients", "see_doctor_if")
