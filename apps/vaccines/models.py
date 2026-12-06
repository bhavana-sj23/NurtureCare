"""Models and schedule helpers for India's Universal Immunisation Programme."""

from datetime import date, timedelta

from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Child


class Vaccine(models.Model):
    """A vaccine in the child immunisation schedule."""

    name = models.CharField(_("vaccine name"), max_length=120)
    age_in_weeks = models.PositiveIntegerField(
        _("recommended age (weeks)"),
        help_text=_("0 for at birth, 6 for 6 weeks, 39 for 9 months, etc."),
    )
    doses = models.CharField(_("doses"), max_length=50, default="1 dose")
    price = models.CharField(
        _("price"),
        max_length=120,
        default="Free at government centres",
    )
    info = models.TextField(_("short info for parents"))

    class Meta:
        ordering = ["age_in_weeks", "name"]
        verbose_name = _("vaccine")
        verbose_name_plural = _("vaccines")

    def __str__(self):
        return f"{self.name} ({self.when_label()})"

    def when_label(self) -> str:
        """Return a simple human-readable age label."""
        if self.age_in_weeks == 0:
            return _("At birth")
        if self.age_in_weeks < 16:
            return _("%(w)d weeks") % {"w": self.age_in_weeks}
        months = round(self.age_in_weeks / 4.33)
        if months < 24:
            return _("%(m)d months") % {"m": months}
        years = months // 12
        return _("%(y)d years") % {"y": years}


class VaccineRecord(models.Model):
    """Tracks vaccines already given to a child."""

    child = models.ForeignKey(
        Child, on_delete=models.CASCADE, related_name="vaccine_records"
    )
    vaccine = models.ForeignKey(
        Vaccine, on_delete=models.CASCADE, related_name="records"
    )
    given_date = models.DateField(default=date.today)

    class Meta:
        unique_together = ("child", "vaccine")
        verbose_name = _("vaccine record")
        verbose_name_plural = _("vaccine records")

    def __str__(self):
        return f"{self.child.name} - {self.vaccine.name}"


def get_child_vaccine_schedule(child: Child, today: date | None = None) -> dict:
    """Group all vaccines for a child into overdue, due_soon, upcoming, and given."""
    today = today or date.today()
    soon_cutoff = today + timedelta(days=7)

    given_ids = set(
        VaccineRecord.objects.filter(child=child).values_list(
            "vaccine_id", flat=True
        )
    )

    schedule = {
        "overdue": [],
        "due_soon": [],
        "upcoming": [],
        "given": [],
    }

    for vaccine in Vaccine.objects.all():
        due_date = child.date_of_birth + timedelta(weeks=vaccine.age_in_weeks)
        item = {
            "vaccine": vaccine,
            "due_date": due_date,
            "when_label": vaccine.when_label(),
        }
        if vaccine.id in given_ids:
            schedule["given"].append(item)
        elif due_date < today:
            schedule["overdue"].append(item)
        elif due_date <= soon_cutoff:
            schedule["due_soon"].append(item)
        else:
            schedule["upcoming"].append(item)

    return schedule
