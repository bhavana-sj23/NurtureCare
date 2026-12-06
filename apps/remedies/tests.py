"""Tests for searchable home remedies and red-flag doctor warnings."""

from django.test import TestCase
from django.urls import reverse

from .models import Remedy


class RemediesTests(TestCase):
    fixtures = ["remedies_seed.json"]

    def test_remedy_list_and_search(self):
        resp = self.client.get(reverse("remedies:list") + "?q=cough")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Cough")

    def test_remedy_detail_has_red_doctor_box_and_safety_rule(self):
        cough = Remedy.objects.get(problem__icontains="Cough")
        resp = self.client.get(reverse("remedies:detail", args=[cough.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "See a doctor immediately if")
        self.assertContains(resp, "NEVER give honey")
