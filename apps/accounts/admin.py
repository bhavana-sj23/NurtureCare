"""Admin configuration for ParentUser and Child models."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _

from .models import Child, ParentUser


class ChildInline(admin.TabularInline):
    """Inline view of a parent's children inside ParentUserAdmin."""

    model = Child
    extra = 0
    fields = ("name", "date_of_birth", "gender")


@admin.register(ParentUser)
class ParentUserAdmin(UserAdmin):
    """Admin configuration for email-based ParentUser."""

    model = ParentUser
    list_display = ("email", "is_staff", "is_active", "date_joined")
    list_filter = ("is_staff", "is_active")
    search_fields = ("email",)
    ordering = ("email",)
    inlines = [ChildInline]

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (_("Important dates"), {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2"),
            },
        ),
    )


@admin.register(Child)
class ChildAdmin(admin.ModelAdmin):
    """Admin configuration for Child profiles."""

    list_display = ("name", "parent", "date_of_birth", "gender", "created_at")
    list_filter = ("gender", "date_of_birth")
    search_fields = ("name", "parent__email")
    ordering = ("-date_of_birth",)
