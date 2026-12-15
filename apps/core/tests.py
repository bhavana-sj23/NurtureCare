"""Tests for free government schemes guide."""

from django.test import TestCase
from django.urls import reverse

from .models import GovernmentScheme


class GovernmentSchemesTests(TestCase):
    fixtures = ["schemes_seed.json"]

    def test_schemes_page_and_search(self):
        self.assertGreaterEqual(GovernmentScheme.objects.count(), 6)
        resp = self.client.get(reverse("core:schemes"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "JSSK")
        self.assertContains(resp, "RBSK")

        search_resp = self.client.get(reverse("core:schemes") + "?q=Poshan")
        self.assertEqual(search_resp.status_code, 200)
        self.assertContains(search_resp, "Poshan")
        self.assertNotContains(search_resp, "PMMVY")
