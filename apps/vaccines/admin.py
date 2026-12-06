"""Admin configuration for Vaccine and VaccineRecord models."""

from django.contrib import admin

from .models import Vaccine, VaccineRecord


@admin.register(Vaccine)
class VaccineAdmin(admin.ModelAdmin):
    list_display = ("name", "age_in_weeks", "doses", "price")
    list_filter = ("age_in_weeks", "price")
    search_fields = ("name", "info")
    ordering = ("age_in_weeks", "name")


@admin.register(VaccineRecord)
class VaccineRecordAdmin(admin.ModelAdmin):
    list_display = ("child", "vaccine", "given_date")
    list_filter = ("given_date", "vaccine")
    search_fields = ("child__name", "child__parent__email", "vaccine__name")
