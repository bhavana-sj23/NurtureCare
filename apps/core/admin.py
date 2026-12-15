"""Admin configuration for GovernmentScheme."""

from django.contrib import admin

from .models import GovernmentScheme


@admin.register(GovernmentScheme)
class GovernmentSchemeAdmin(admin.ModelAdmin):
    list_display = ("short_code", "name", "target_group", "where_to_get")
    list_filter = ("where_to_get",)
    search_fields = ("name", "short_code", "target_group", "benefit_summary")
