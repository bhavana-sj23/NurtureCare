"""Management command to email vaccine reminders 3 days before and on due date."""

from datetime import date, timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand

from apps.accounts.models import Child
from apps.vaccines.models import Vaccine, VaccineRecord


class Command(BaseCommand):
    help = "Send email reminders to parents 3 days before and on vaccine due dates."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print reminders without sending emails.",
        )

    def handle(self, *args, **options):
        today = date.today()
        in_three_days = today + timedelta(days=3)
        dry_run = options["dry_run"]

        vaccines = list(Vaccine.objects.all())
        sent_count = 0

        for child in Child.objects.select_related("parent").all():
            given_ids = set(
                VaccineRecord.objects.filter(child=child).values_list(
                    "vaccine_id", flat=True
                )
            )
            due_today = []
            due_in_3_days = []

            for v in vaccines:
                if v.id in given_ids:
                    continue
                due_date = child.date_of_birth + timedelta(weeks=v.age_in_weeks)
                if due_date == today:
                    due_today.append(v)
                elif due_date == in_three_days:
                    due_in_3_days.append(v)

            if not due_today and not due_in_3_days:
                continue

            lines = [
                f"Hello,",
                f"",
                f"This is a vaccine reminder for {child.name} from NurtureCare.",
                "",
            ]
            if due_today:
                lines.append("DUE TODAY:")
                for v in due_today:
                    lines.append(f"- {v.name} ({v.doses}) - {v.price}")
                lines.append("")
            if due_in_3_days:
                lines.append(f"DUE IN 3 DAYS ({in_three_days.strftime('%d %b %Y')}):")
                for v in due_in_3_days:
                    lines.append(f"- {v.name} ({v.doses}) - {v.price}")
                lines.append("")

            lines.append(
                "Please visit your nearest Primary Health Centre (PHC) or Anganwadi."
            )
            body = "\n".join(lines)
            subject = f"NurtureCare: Vaccine reminder for {child.name}"

            if dry_run:
                self.stdout.write(
                    f"[DRY RUN] To: {child.parent.email} | {subject}"
                )
            else:
                send_mail(
                    subject=subject,
                    message=body,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[child.parent.email],
                    fail_silently=False,
                )
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Sent reminder to {child.parent.email} for {child.name}"
                    )
                )
            sent_count += 1

        self.stdout.write(
            self.style.SUCCESS(f"Done. Total reminders processed: {sent_count}")
        )
