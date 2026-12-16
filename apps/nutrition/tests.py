"""Tests for nutrition guidelines, food evaluation, and WHO growth tracker."""

from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Child

from .models import AgeGroup, GrowthRecord
from .services import evaluate_food_for_age

ParentUser = get_user_model()


class NutritionAndGrowthTests(TestCase):
    fixtures = ["nutrition_seed.json"]

    def setUp(self):
        self.parent = ParentUser.objects.create_user(
            email="n@example.com", password="StrongPassword123!"
        )
        self.child = Child.objects.create(
            parent=self.parent,
            name="Diya",
            date_of_birth=date.today() - timedelta(days=365),
            gender="F",
        )

    def test_nutrition_guidelines_page_loads(self):
        self.assertEqual(AgeGroup.objects.count(), 4)
        resp = self.client.get(reverse("nutrition:index") + "?age=6-12m")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Ragi")

    def test_evaluate_food_for_age_rules(self):
        # Under 6 months -> red
        res_infant = evaluate_food_for_age({"name": "Banana"}, age_months=4)
        self.assertEqual(res_infant["color"], "red")

        # Honey under 1 year -> red
        res_honey = evaluate_food_for_age(
            {"name": "Honey Biscuit", "ingredients": "wheat, honey"},
            age_months=9,
        )
        self.assertEqual(res_honey["color"], "red")

        # Low sugar/salt home-like food for 18 months -> green
        res_ok = evaluate_food_for_age(
            {"name": "Ragi Malt", "sugars_100g": 1.0, "salt_100g": 0.1},
            age_months=18,
        )
        self.assertEqual(res_ok["color"], "green")

        # Missing nutrition data -> yellow (never green)
        res_missing = evaluate_food_for_age({"name": "Unknown Packet"}, age_months=18)
        self.assertEqual(res_missing["color"], "yellow")

        # Ultra-processed instant noodles under 2 years -> red
        res_maggi = evaluate_food_for_age({"name": "maggi"}, age_months=18)
        self.assertEqual(res_maggi["color"], "red")

    @patch("apps.nutrition.views.fetch_barcode_open_food_facts")
    def test_barcode_scan_view(self, mock_fetch):
        mock_fetch.return_value = {
            "name": "Oats Porridge",
            "brand": "Test",
            "calories_100g": 350,
            "protein_100g": 12,
            "sugars_100g": 2,
            "salt_100g": 0.05,
            "is_approximate": False,
        }
        resp = self.client.get(reverse("nutrition:scan") + "?barcode=123456")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Oats Porridge")

    def test_growth_tracker_flags_low_weight(self):
        self.client.force_login(self.parent)
        resp = self.client.post(
            reverse("nutrition:growth_child", args=[self.child.id]),
            {
                "weight_kg": "5.0",
                "height_cm": "73.0",
                "recorded_date": date.today().isoformat(),
            },
        )
        self.assertRedirects(
            resp, reverse("nutrition:growth_child", args=[self.child.id])
        )
        rec = GrowthRecord.objects.get(child=self.child)
        self.assertEqual(rec.who_status()["level"], "red")

        get_resp = self.client.get(
            reverse("nutrition:growth_child", args=[self.child.id])
        )
        self.assertContains(get_resp, "growthChart")
        self.assertContains(get_resp, "growth-weights")
        self.assertContains(get_resp, "Malnutrition Predictor")

    @patch("apps.nutrition.services._call_gemini_text", return_value="Morning: Ragi malt (half katori)")
    def test_meal_planner_view(self, _mock_ai):
        self.client.force_login(self.parent)
        resp = self.client.post(
            reverse("nutrition:meal_planner"),
            {"child_id": self.child.id, "ingredients": "ragi, banana, moong dal"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Morning: Ragi malt")

    def test_meal_planner_blocks_junk_food(self):
        self.client.force_login(self.parent)
        resp = self.client.post(
            reverse("nutrition:meal_planner"),
            {"child_id": self.child.id, "ingredients": "pizza"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "healthy home ingredients")

    @patch("apps.nutrition.views.ask_ai_about_food", return_value="Instant noodles are high in salt. Try homemade vegetable khichdi instead.")
    def test_scan_ask_ai_food_view(self, _mock_ai):
        resp = self.client.get(reverse("nutrition:scan") + "?ai_food=maggi")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "homemade vegetable khichdi")
