"""Models for free government child and mother health schemes."""

from django.db import models
from django.utils.translation import gettext_lazy as _


class GovernmentScheme(models.Model):
    """Free government health and nutrition scheme available at PHCs/Anganwadis."""

    name = models.CharField(_("scheme name"), max_length=160)
    short_code = models.CharField(_("short code"), max_length=30, blank=True)
    target_group = models.CharField(_("who can get this"), max_length=160)
    benefit_summary = models.TextField(_("free benefits"))
    where_to_get = models.CharField(
        _("where to apply / get"), max_length=200, default="Nearest Anganwadi or PHC"
    )
    documents_needed = models.CharField(
        _("what to carry"), max_length=200, blank=True
    )

    class Meta:
        ordering = ["id"]
        verbose_name = _("government scheme")
        verbose_name_plural = _("government schemes")

    def __str__(self):
        return f"{self.short_code} - {self.name}" if self.short_code else self.name
