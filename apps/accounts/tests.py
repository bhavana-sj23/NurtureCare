"""Tests for parent accounts, child profiles, and core UI/PWA routes."""

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Child, ChildMilestone, Milestone

ParentUser = get_user_model()


class AccountsAndCoreTests(TestCase):
    """Verify parent auth, child CRUD, data isolation, and PWA/UI elements."""

    fixtures = ["milestones_seed.json"]

    def setUp(self):
        self.parent = ParentUser.objects.create_user(
            email="asha@example.com", password="StrongPassword123!"
        )
        self.other_parent = ParentUser.objects.create_user(
            email="ravi@example.com", password="StrongPassword123!"
        )

    def test_home_page_has_emergency_and_disclaimer(self):
        response = self.client.get(reverse("accounts:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "tel:108")
        self.assertContains(response, "Medical Disclaimer")

    def test_pwa_manifest_and_service_worker(self):
        manifest = self.client.get(reverse("pwa_manifest"))
        self.assertEqual(manifest.status_code, 200)
        self.assertIn("NurtureCare", manifest.content.decode())

        sw = self.client.get(reverse("pwa_sw"))
        self.assertEqual(sw.status_code, 200)
        self.assertIn("CACHE_NAME", sw.content.decode())

    def test_parent_signup_creates_user_and_redirects_to_add_child(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {
                "email": "meera@example.com",
                "password1": "SafePass9876!",
                "password2": "SafePass9876!",
            },
        )
        self.assertRedirects(response, reverse("accounts:child_add"))
        self.assertTrue(
            ParentUser.objects.filter(email="meera@example.com").exists()
        )

    def test_parent_can_add_edit_and_delete_child(self):
        self.client.force_login(self.parent)
        dob = (date.today() - timedelta(days=120)).isoformat()

        # Add child
        add_resp = self.client.post(
            reverse("accounts:child_add"),
            {"name": "Diya", "date_of_birth": dob, "gender": "F"},
        )
        self.assertRedirects(add_resp, reverse("accounts:dashboard"))
        child = Child.objects.get(parent=self.parent, name="Diya")

        # Edit child
        edit_resp = self.client.post(
            reverse("accounts:child_edit", args=[child.id]),
            {"name": "Diya K", "date_of_birth": dob, "gender": "F"},
        )
        self.assertRedirects(edit_resp, reverse("accounts:dashboard"))
        child.refresh_from_db()
        self.assertEqual(child.name, "Diya K")

        # Delete child
        del_resp = self.client.post(
            reverse("accounts:child_delete", args=[child.id])
        )
        self.assertRedirects(del_resp, reverse("accounts:dashboard"))
        self.assertFalse(Child.objects.filter(pk=child.id).exists())

    def test_parent_cannot_access_other_parents_child(self):
        child = Child.objects.create(
            parent=self.other_parent,
            name="Aarav",
            date_of_birth=date.today() - timedelta(days=200),
            gender="M",
        )
        self.client.force_login(self.parent)
        resp_edit = self.client.get(
            reverse("accounts:child_edit", args=[child.id])
        )
        self.assertEqual(resp_edit.status_code, 404)

        resp_del = self.client.post(
            reverse("accounts:child_delete", args=[child.id])
        )
        self.assertEqual(resp_del.status_code, 404)
        self.assertTrue(Child.objects.filter(pk=child.id).exists())

    def test_language_switcher(self):
        resp = self.client.post(
            reverse("set_language"),
            {"language": "hi", "next": reverse("accounts:home")},
        )
        self.assertEqual(resp.status_code, 302)

    def test_health_card_view_and_isolation(self):
        child = Child.objects.create(
            parent=self.parent,
            name="Meenu",
            date_of_birth=date.today() - timedelta(days=180),
            gender="F",
        )
        self.client.force_login(self.parent)
        resp = self.client.get(reverse("accounts:health_card", args=[child.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Child Health Card")
        self.assertContains(resp, "Meenu")

        self.client.force_login(self.other_parent)
        resp_other = self.client.get(reverse("accounts:health_card", args=[child.id]))
        self.assertEqual(resp_other.status_code, 404)

    def test_milestones_checklist_and_toggle(self):
        self.assertGreaterEqual(Milestone.objects.count(), 14)
        child = Child.objects.create(
            parent=self.parent,
            name="Rohan",
            date_of_birth=date.today() - timedelta(days=365),
            gender="M",
        )
        self.client.force_login(self.parent)
        resp = self.client.get(reverse("accounts:milestones", args=[child.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Developmental Milestones")

        m = Milestone.objects.first()
        toggle_resp = self.client.post(
            reverse("accounts:toggle_milestone", args=[child.id, m.id])
        )
        self.assertRedirects(
            toggle_resp, reverse("accounts:milestones", args=[child.id])
        )
        self.assertTrue(
            ChildMilestone.objects.filter(child=child, milestone=m).exists()
        )

        # Undo
        self.client.post(
            reverse("accounts:toggle_milestone", args=[child.id, m.id])
        )
        self.assertFalse(
            ChildMilestone.objects.filter(child=child, milestone=m).exists()
        )
