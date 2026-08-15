from django.core.management.base import BaseCommand
from hr.utils import close_stale_attendance


class Command(BaseCommand):
    help = "Marks past attendance records with missing check-out as 'forgot_to_sign_out'."

    def handle(self, *args, **options):
        close_stale_attendance()
        self.stdout.write(self.style.SUCCESS("Stale attendance records updated."))