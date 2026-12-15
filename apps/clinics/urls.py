"""URL routes for the clinics app."""

from django.urls import path

from . import views

app_name = "clinics"

urlpatterns = [
    path("", views.clinics_index_view, name="index"),
    path("nearby/", views.clinics_nearby_api, name="nearby_api"),
    path("janaushadhi/", views.janaushadhi_view, name="janaushadhi"),
    path("janaushadhi/nearby/", views.janaushadhi_nearby_api, name="janaushadhi_api"),
    path("helplines/", views.helplines_view, name="helplines"),
    path("save/", views.save_clinic_view, name="save_clinic"),
    path(
        "helplines/delete/<int:contact_id>/",
        views.delete_contact_view,
        name="delete_contact",
    ),
]
