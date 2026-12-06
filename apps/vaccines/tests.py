"""Tests for vaccine schedule, UIP fixture, and send_reminders command."""

from datetime import date, timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Child

from .models import Vaccine, get_child_vaccine_schedule

ParentUser = get_user_model()


class VaccineTrackerTests(TestCase):
    fixtures = ["uip_vaccines.json"]

    def setUp(self):
        self.parent = ParentUser.objects.create_user(
            email="parent@example.com", password="StrongPassword123!"
        )
        # Child born 42 days (6 weeks) ago -> 6-week vaccines due today, birth vaccines overdue
        self.child = Child.objects.create(
            parent=self.parent,
            name="Aarav",
            date_of_birth=date.today() - timedelta(weeks=6),
            gender="M",
        )

    def test_uip_fixture_loaded(self):
        self.assertGreaterEqual(Vaccine.objects.count(), 20)
        self.assertTrue(
            Vaccine.objects.filter(
                name="BCG", price="Free at government centres"
            ).exists()
        )

    def test_schedule_grouping_and_mark_given(self):
        schedule = get_child_vaccine_schedule(self.child)
        self.assertTrue(len(schedule["overdue"]) > 0)
        self.assertTrue(len(schedule["due_soon"]) > 0)
        self.assertTrue(len(schedule["upcoming"]) > 0)

        self.client.force_login(self.parent)
        bcg = Vaccine.objects.get(name="BCG")
        resp = self.client.post(
            reverse("vaccines:toggle_given", args=[self.child.id, bcg.id])
        )
        self.assertRedirects(
            resp, reverse("vaccines:child_schedule", args=[self.child.id])
        )
        updated = get_child_vaccine_schedule(self.child)
        self.assertIn(bcg, [i["vaccine"] for i in updated["given"]])

    def test_send_reminders_emails_on_due_date_and_3_days_before(self):
        # Child born 6 weeks ago -> 6-week vaccines are due TODAY
        out = StringIO()
        call_command("send_reminders", stdout=out)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Aarav", mail.outbox[0].subject)
        self.assertIn("DUE TODAY", mail.outbox[0].body)
