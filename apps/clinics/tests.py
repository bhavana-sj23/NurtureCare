"""Tests for nearest clinics view and Overpass/fallback API."""

import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import SavedContact

ParentUser = get_user_model()


class ClinicsTests(TestCase):
    fixtures = ["clinics_seed.json"]

    def test_clinics_page_renders_leaflet_and_fallback(self):
        resp = self.client.get(reverse("clinics:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Primary Health Centre")
        self.assertContains(resp, "leaflet")

    @patch("apps.clinics.views.requests.get", side_effect=Exception("Offline"))
    @patch("apps.clinics.views.requests.post", side_effect=Exception("Offline"))
    def test_nearby_api_falls_back_to_verified_phcs(self, _mock_post, _mock_get):
        resp = self.client.get(
            reverse("clinics:nearby_api") + "?lat=12.97&lng=77.59"
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["source"], "fallback")
        self.assertGreaterEqual(len(data["clinics"]), 1)

    @patch("apps.clinics.views._geocode_place", return_value=(13.052, 77.512, "Bagalagunte, Bengaluru"))
    @patch("apps.clinics.views._fetch_overpass", return_value=[{"name": "Local PHC", "type": "Clinic", "lat": 13.053, "lng": 77.513, "distance_km": 0.15, "travel_time": "~2 min", "address": "", "verified": False}])
    def test_manual_place_search(self, _mock_overpass, _mock_geo):
        resp = self.client.get(reverse("clinics:nearby_api") + "?q=Bagalagunte")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["location"]["label"], "Bagalagunte, Bengaluru")
        self.assertEqual(data["clinics"][0]["name"], "Local PHC")

    def test_helplines_and_save_asha_and_centre(self):
        resp = self.client.get(reverse("clinics:helplines"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "tel:108")
        self.assertContains(resp, "tel:104")
        self.assertContains(resp, "tel:1098")

        parent = ParentUser.objects.create_user(
            email="asha_test@example.com", password="StrongPassword123!"
        )
        self.client.force_login(parent)

        # Save ASHA contact
        add_resp = self.client.post(
            reverse("clinics:helplines"),
            {
                "name": "Sunita ASHA",
                "role": "asha",
                "phone": "9876543210",
                "address": "Ward 4",
            },
        )
        self.assertRedirects(add_resp, reverse("clinics:helplines"))
        self.assertTrue(
            SavedContact.objects.filter(parent=parent, name="Sunita ASHA").exists()
        )

        # Save clinic centre via JSON endpoint
        save_resp = self.client.post(
            reverse("clinics:save_clinic"),
            data=json.dumps(
                {
                    "name": "Bagalagunte PHC",
                    "address": "Main Rd",
                    "lat": 13.05,
                    "lng": 77.51,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(save_resp.status_code, 200)
        self.assertTrue(
            SavedContact.objects.filter(
                parent=parent, name="Bagalagunte PHC", role="phc"
            ).exists()
        )

    def test_janaushadhi_page_and_api(self):
        resp = self.client.get(reverse("clinics:janaushadhi"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Janaushadhi")

        with patch(
            "apps.clinics.views._geocode_place",
            return_value=(13.052, 77.512, "Bagalagunte, Bengaluru"),
        ):
            api_resp = self.client.get(
                reverse("clinics:janaushadhi_api") + "?q=Bagalagunte"
            )
            self.assertEqual(api_resp.status_code, 200)
