"""Models for safe home remedies and red-flag doctor warnings."""

from django.db import models
from django.utils.translation import gettext_lazy as _


class Remedy(models.Model):
    """Home care guide for common childhood symptoms with clear safety rules."""

    problem = models.CharField(_("problem"), max_length=120)
    symptoms = models.TextField(_("common symptoms"))
    ingredients = models.TextField(_("simple home items needed"))
    remedy_steps = models.TextField(_("step-by-step home care"))
    see_doctor_if = models.TextField(
        _("see a doctor immediately if"),
        help_text=_("Red-flag danger signs requiring urgent medical care."),
    )
    age_warning = models.CharField(
        _("age safety warning"),
        max_length=255,
        blank=True,
        help_text=_("e.g., Do NOT give honey to babies under 1 year old."),
    )

    class Meta:
        ordering = ["problem"]
        verbose_name = _("home remedy")
        verbose_name_plural = _("home remedies")

    def __str__(self):
        return self.problem
