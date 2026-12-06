"""Models for verified PHCs and parent-saved ASHA/Anganwadi/clinic contacts."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Clinic(models.Model):
    """Manually added verified PHC or clinic for offline fallback."""

    TYPE_CHOICES = [
        ("phc", _("Primary Health Centre (PHC)")),
        ("hospital", _("Government Hospital")),
        ("clinic", _("Clinic / Doctor")),
    ]

    name = models.CharField(_("clinic name"), max_length=150)
    clinic_type = models.CharField(
        _("type"), max_length=20, choices=TYPE_CHOICES, default="phc"
    )
    latitude = models.FloatField(_("latitude"))
    longitude = models.FloatField(_("longitude"))
    address = models.CharField(_("address / village"), max_length=255, blank=True)
    phone = models.CharField(_("phone"), max_length=30, blank=True)
    is_verified_phc = models.BooleanField(_("verified PHC"), default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("clinic")
        verbose_name_plural = _("clinics")

    def __str__(self):
        return self.name


class SavedContact(models.Model):
    """Parent's saved ASHA worker, Anganwadi centre, or health centre."""

    ROLE_CHOICES = [
        ("asha", _("ASHA Worker")),
        ("anganwadi", _("Anganwadi Centre")),
        ("phc", _("Health Centre / PHC")),
        ("doctor", _("Doctor / Clinic")),
    ]

    parent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_contacts",
    )
    name = models.CharField(_("name"), max_length=150)
    role = models.CharField(
        _("type"), max_length=20, choices=ROLE_CHOICES, default="asha"
    )
    phone = models.CharField(_("phone number"), max_length=30, blank=True)
    address = models.CharField(
        _("centre / village / address"), max_length=255, blank=True
    )
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("saved contact")
        verbose_name_plural = _("saved contacts")

    def __str__(self):
        return f"{self.name} ({self.get_role_display()})"
