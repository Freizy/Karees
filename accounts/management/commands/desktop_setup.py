import shutil
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from decouple import config

from accounts.models import UserRole


class Command(BaseCommand):
    help = "First-launch setup for Electron single-PC builds: backup SQLite, migrate, seed admin."

    def handle(self, *args, **options):
        # 1. Backup SQLite DB (keep last 7) - sqlite mode only
        db = settings.DATABASES['default']
        if db['ENGINE'] == 'django.db.backends.sqlite3':
            db_path = Path(db['NAME'])
            if db_path.exists():
                backup_dir = db_path.parent / 'backups'
                backup_dir.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                dest = backup_dir / f"{db_path.stem}_{stamp}{db_path.suffix}"
                shutil.copy2(db_path, dest)
                self.stdout.write(f"DB backup: {dest}")
                for old in sorted(backup_dir.glob(f"{db_path.stem}_*{db_path.suffix}"))[:-7]:
                    old.unlink()

        # 2. Migrate
        call_command('migrate', '--noinput')

        # 3. Seed admin if no superuser exists
        User = get_user_model()
        if not User.objects.filter(is_superuser=True).exists():
            username = config('DESKTOP_ADMIN_USER', default='admin')
            password = config('DESKTOP_ADMIN_PASSWORD', default='')
            email = config('DESKTOP_ADMIN_EMAIL', default='')
            if not password:
                self.stdout.write(
                    self.style.WARNING(
                        "No superuser found and DESKTOP_ADMIN_PASSWORD is not set - skipping admin seed. "
                        "Set DESKTOP_ADMIN_USER/DESKTOP_ADMIN_PASSWORD env vars."
                    )
                )
            else:
                admin_user = User.objects.create_superuser(username=username, email=email, password=password)
                UserRole.objects.get_or_create(user=admin_user, role='admin')
                self.stdout.write(self.style.SUCCESS(f"Seeded admin user '{username}' with full access. Change the password after login."))
        else:
            self.stdout.write("Superuser already exists - skipping seed.")
