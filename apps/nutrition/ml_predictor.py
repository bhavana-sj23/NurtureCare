"""Loads the Colab-trained growth risk model (.joblib) and predicts child risk."""

import warnings
from pathlib import Path

import joblib
import pandas as pd
from django.utils.translation import gettext as _
from sklearn.exceptions import InconsistentVersionWarning

from .models import _interpolate_who_cutoff

MODEL_PATH = Path(__file__).resolve().parent / "ml" / "growth_risk_model.joblib"
_MODEL_BUNDLE = None


def _load_bundle():
    """Load and cache the joblib model bundle if present."""
    global _MODEL_BUNDLE
    if _MODEL_BUNDLE is not None:
        return _MODEL_BUNDLE
    if not MODEL_PATH.exists():
        return None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", InconsistentVersionWarning)
        _MODEL_BUNDLE = joblib.load(MODEL_PATH)
    return _MODEL_BUNDLE


def predict_growth_risk(record) -> dict | None:
    """Predict Healthy / At Risk / Malnourished using the trained MLP model."""
    bundle = _load_bundle()
    if not bundle:
        return None

    model = bundle["model"]
    features = bundle.get(
        "features",
        ["age_months", "gender_code", "weight_kg", "height_cm", "bmi"],
    )
    classes = bundle.get(
        "classes", {0: "Healthy", 1: "At Risk", 2: "Malnourished"}
    )

    age_months = float(record.age_months_at_record())
    gender_code = 1 if record.child.gender == "M" else 0
    weight_kg = float(record.weight_kg)
    height_cm = float(record.height_cm)
    bmi = round(weight_kg / ((height_cm / 100.0) ** 2), 4)

    min_w, min_h = _interpolate_who_cutoff(age_months)
    if (
        weight_kg > min_w * 2.4
        or height_cm > min_h * 1.35
        or weight_kg < min_w * 0.5
        or height_cm < min_h * 0.7
    ):
        return {
            "label": _("Review required"),
            "confidence": None,
            "level": "yellow",
            "bmi": round(bmi, 1),
            "message": _(
                "Measurement looks unusual for %(age)s months. Please verify weight, height, and date of birth."
            )
            % {"age": age_months},
        }

    row = pd.DataFrame(
        [
            {
                "age_months": age_months,
                "gender_code": gender_code,
                "weight_kg": weight_kg,
                "height_cm": height_cm,
                "bmi": bmi,
            }
        ]
    )[features]

    pred_id = int(model.predict(row)[0])
    probs = model.predict_proba(row)[0]
    confidence = round(float(probs[pred_id]) * 100, 1)
    label = classes.get(pred_id, "Healthy")

    level_map = {"Healthy": "green", "At Risk": "yellow", "Malnourished": "red"}
    msg_map = {
        "Healthy": _("Growth looks healthy for this age (BMI %(bmi).1f).") % {"bmi": bmi},
        "At Risk": _("Borderline growth — focus on nutrient-rich meals and re-check soon (BMI %(bmi).1f).") % {"bmi": bmi},
        "Malnourished": _("High malnutrition risk — please visit your Anganwadi or PHC soon (BMI %(bmi).1f).") % {"bmi": bmi},
    }

    return {
        "label": label,
        "confidence": confidence,
        "level": level_map.get(label, "yellow"),
        "bmi": round(bmi, 1),
        "message": msg_map.get(label, ""),
    }
