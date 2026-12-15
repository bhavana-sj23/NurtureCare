"""URL routes for the accounts app."""

from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("signup/", views.signup_view, name="signup"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("children/add/", views.child_add_view, name="child_add"),
    path(
        "children/<int:child_id>/edit/",
        views.child_edit_view,
        name="child_edit",
    ),
    path(
        "children/<int:child_id>/delete/",
        views.child_delete_view,
        name="child_delete",
    ),
    path(
        "children/<int:child_id>/health-card/",
        views.child_health_card_view,
        name="health_card",
    ),
    path(
        "children/<int:child_id>/milestones/",
        views.child_milestones_view,
        name="milestones",
    ),
    path(
        "children/<int:child_id>/milestones/toggle/<int:milestone_id>/",
        views.toggle_milestone_view,
        name="toggle_milestone",
    ),
]
