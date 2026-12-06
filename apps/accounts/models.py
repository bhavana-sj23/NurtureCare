"""Models for parent accounts and children in NurtureCare."""

from datetime import date

from django.conf import settings
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class ParentUserManager(BaseUserManager):
    """Custom manager for email-based ParentUser accounts."""

    def create_user(self, email, password=None, **extra_fields):
        """Create and save a regular parent user with email and password."""
        if not email:
            raise ValueError(_("Please enter an email address."))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Create and save a superuser for Django admin access."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email, password, **extra_fields)


class ParentUser(AbstractBaseUser, PermissionsMixin):
    """Minimal parent user model storing only email and hashed password."""

    email = models.EmailField(_("email address"), unique=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = ParentUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = _("parent")
        verbose_name_plural = _("parents")

    def __str__(self):
        return self.email


class Child(models.Model):
    """A child profile linked to a parent account."""

    GENDER_CHOICES = [
        ("F", _("Girl")),
        ("M", _("Boy")),
        ("O", _("Other")),
    ]

    parent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="children",
    )
    name = models.CharField(_("child's name"), max_length=100)
    date_of_birth = models.DateField(_("date of birth"))
    gender = models.CharField(
        _("gender"), max_length=1, choices=GENDER_CHOICES
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_of_birth", "name"]
        verbose_name = _("child")
        verbose_name_plural = _("children")

    def __str__(self):
        return f"{self.name} ({self.parent.email})"

    def age_in_days(self) -> int:
        """Return the child's age in days (clamped to 0 if future date)."""
        return max(0, (date.today() - self.date_of_birth).days)

    def age_in_weeks(self) -> int:
        """Return the child's age in completed weeks."""
        return self.age_in_days() // 7

    def age_in_months(self) -> float:
        """Return approximate age in months for nutrition and growth checks."""
        return round(self.age_in_days() / 30.4375, 1)

    def age_display(self) -> str:
        """Return a short, easy-to-read age string for parents."""
        days = self.age_in_days()
        if days < 14:
            return _("%(days)d days") % {"days": days}
        if days < 60:
            weeks = days // 7
            return _("%(weeks)d weeks") % {"weeks": weeks}
        months = int(days // 30.4375)
        if months < 24:
            return _("%(months)d months") % {"months": months}
        years = months // 12
        rem_months = months % 12
        if rem_months:
            return _("%(years)d yr %(months)d mo") % {
                "years": years,
                "months": rem_months,
            }
        return _("%(years)d years") % {"years": years}
