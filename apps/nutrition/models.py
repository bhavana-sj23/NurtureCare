"""Models for age-based nutrition guidelines and child growth tracking."""

from datetime import date

from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Child


class AgeGroup(models.Model):
    """Child age group for nutritional guidelines."""

    CODE_CHOICES = [
        ("0-6m", _("0–6 months")),
        ("6-12m", _("6–12 months")),
        ("1-3y", _("1–3 years")),
        ("3-5y", _("3–5 years")),
    ]

    code = models.CharField(_("code"), max_length=10, unique=True, choices=CODE_CHOICES)
    label = models.CharField(_("label"), max_length=60)
    min_months = models.PositiveIntegerField(_("min months"), default=0)
    max_months = models.PositiveIntegerField(_("max months"), default=6)
    summary = models.TextField(_("simple feeding advice"))

    class Meta:
        ordering = ["min_months"]
        verbose_name = _("age group")
        verbose_name_plural = _("age groups")

    def __str__(self):
        return self.label


class FoodCategory(models.Model):
    """Food group advice with local Indian examples for an age group."""

    CATEGORY_CHOICES = [
        ("carbs", _("Carbohydrates / Grains")),
        ("protein", _("Protein")),
        ("fats", _("Healthy Fats")),
        ("dairy", _("Dairy")),
        ("fruits", _("Fruits")),
        ("vegetables", _("Vegetables")),
    ]

    age_group = models.ForeignKey(
        AgeGroup, on_delete=models.CASCADE, related_name="categories"
    )
    category_type = models.CharField(
        _("category"), max_length=20, choices=CATEGORY_CHOICES
    )
    title = models.CharField(_("heading"), max_length=100)
    examples = models.TextField(
        _("local Indian food examples"),
        help_text=_("e.g., Ragi malt, moong dal, mashed banana, egg"),
    )
    portion_advice = models.TextField(_("how much to give"))
    image = models.ImageField(
        _("photo"), upload_to="nutrition/", blank=True, null=True
    )

    class Meta:
        ordering = ["age_group__min_months", "category_type"]
        verbose_name = _("food category")
        verbose_name_plural = _("food categories")

    def __str__(self):
        return f"{self.age_group.code} - {self.get_category_type_display()}"


# Simplified WHO -2 SD cutoffs (age_months: (min_weight_kg, min_height_cm))
# Averaged across WHO 2006 standards for quick rural screening.
WHO_MIN_STANDARDS = {
    0: (2.4, 46.1),
    3: (5.0, 57.3),
    6: (6.3, 63.3),
    9: (7.1, 67.5),
    12: (7.7, 71.0),
    18: (8.8, 76.9),
    24: (9.7, 81.7),
    36: (11.3, 88.7),
    48: (12.7, 94.9),
    60: (14.1, 100.7),
}


def _interpolate_who_cutoff(age_months: float) -> tuple[float, float]:
    """Return approximate WHO -2 SD (weight_kg, height_cm) for age in months."""
    clamped = max(0.0, min(60.0, float(age_months)))
    keys = sorted(WHO_MIN_STANDARDS.keys())
    for i in range(len(keys) - 1):
        m1, m2 = keys[i], keys[i + 1]
        if m1 <= clamped <= m2:
            ratio = (clamped - m1) / (m2 - m1)
            w1, h1 = WHO_MIN_STANDARDS[m1]
            w2, h2 = WHO_MIN_STANDARDS[m2]
            return round(w1 + ratio * (w2 - w1), 1), round(h1 + ratio * (h2 - h1), 1)
    return WHO_MIN_STANDARDS[60]


class GrowthRecord(models.Model):
    """Child weight and height measurement with WHO screening check."""

    child = models.ForeignKey(
        Child, on_delete=models.CASCADE, related_name="growth_records"
    )
    recorded_date = models.DateField(_("date"), default=date.today)
    weight_kg = models.FloatField(_("weight (kg)"))
    height_cm = models.FloatField(_("height (cm)"))

    class Meta:
        ordering = ["-recorded_date", "-id"]
        verbose_name = _("growth record")
        verbose_name_plural = _("growth records")

    def __str__(self):
        return f"{self.child.name} ({self.recorded_date}): {self.weight_kg}kg"

    def age_months_at_record(self) -> float:
        days = max(0, (self.recorded_date - self.child.date_of_birth).days)
        return round(days / 30.4375, 1)

    def who_status(self) -> dict:
        """Compare weight and height with WHO -2 SD standards and plausibility."""
        age_m = self.age_months_at_record()
        min_w, min_h = _interpolate_who_cutoff(age_m)
        low_weight = self.weight_kg < min_w
        low_height = self.height_cm < min_h
        high_weight = self.weight_kg > round(min_w * 2.4, 1)
        high_height = self.height_cm > round(min_h * 1.35, 1)

        if high_weight or high_height:
            return {
                "level": "yellow",
                "label": _("Check measurement (unusually high)"),
                "message": _(
                    "%(w)s kg / %(h)s cm looks unusually high for %(age)s months. Please check the numbers or date of birth."
                )
                % {"w": self.weight_kg, "h": self.height_cm, "age": age_m},
            }

        if low_weight and low_height:
            return {
                "level": "red",
                "label": _("Possible malnutrition"),
                "message": _(
                    "Weight (below %(w)s kg) and height (below %(h)s cm) are low for this age. Visit your Anganwadi or PHC soon."
                )
                % {"w": min_w, "h": min_h},
            }
        if low_weight:
            return {
                "level": "red",
                "label": _("Low weight (underweight risk)"),
                "message": _(
                    "Weight is below %(w)s kg for this age. Give extra nutrient-rich meals and visit your Anganwadi or PHC."
                )
                % {"w": min_w},
            }
        if low_height:
            return {
                "level": "yellow",
                "label": _("Low height for age"),
                "message": _(
                    "Height is below %(h)s cm for this age. Focus on protein-rich foods (dal, eggs, milk) and check with a health worker."
                )
                % {"h": min_h},
            }
        return {
            "level": "green",
            "label": _("Healthy growth"),
            "message": _(
                "Weight and height look good for %(age)s months (WHO minimum: %(w)s kg, %(h)s cm)."
            )
            % {"age": age_m, "w": min_w, "h": min_h},
        }
