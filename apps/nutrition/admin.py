"""Admin configuration for nutrition guidelines and growth records."""

from django.contrib import admin

from .models import AgeGroup, FoodCategory, GrowthRecord


class FoodCategoryInline(admin.TabularInline):
    model = FoodCategory
    extra = 1


@admin.register(AgeGroup)
class AgeGroupAdmin(admin.ModelAdmin):
    list_display = ("code", "label", "min_months", "max_months")
    search_fields = ("code", "label", "summary")
    inlines = [FoodCategoryInline]


@admin.register(FoodCategory)
class FoodCategoryAdmin(admin.ModelAdmin):
    list_display = ("title", "age_group", "category_type")
    list_filter = ("age_group", "category_type")
    search_fields = ("title", "examples", "portion_advice")


@admin.register(GrowthRecord)
class GrowthRecordAdmin(admin.ModelAdmin):
    list_display = ("child", "recorded_date", "weight_kg", "height_cm")
    list_filter = ("recorded_date",)
    search_fields = ("child__name", "child__parent__email")
