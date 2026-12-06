"""URL routes for nutrition guidelines, food scanning, and growth tracking."""

from django.urls import path

from . import views

app_name = "nutrition"

urlpatterns = [
    path("", views.nutrition_index_view, name="index"),
    path("scan/", views.food_scan_view, name="scan"),
    path("meal-planner/", views.meal_planner_view, name="meal_planner"),
    path("growth/", views.growth_index_view, name="growth_index"),
    path(
        "growth/<int:child_id>/",
        views.growth_child_view,
        name="growth_child",
    ),
    path(
        "growth/delete/<int:record_id>/",
        views.growth_delete_view,
        name="growth_delete",
    ),
]
