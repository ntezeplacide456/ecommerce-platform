# apps/authorization/management/commands/grant_platform_admin.py
from django.core.management.base import BaseCommand
from apps.accounts.models import User
from apps.authorization.models import PlatformRole


class Command(BaseCommand):
    help = "Assign the platform admin role to a user by email."

    def add_arguments(self, parser):
        parser.add_argument("email", type=str)

    def handle(self, *args, **options):
        email = options["email"]
        user = User.objects.filter(email__iexact=email).first()
        if not user:
            self.stderr.write(f"No user with email {email}")
            return
        role, created = PlatformRole.objects.get_or_create(
            name="platform_admin",
            defaults={"description": "Full platform administration"},
        )
        role.users.add(user)
        self.stdout.write(self.style.SUCCESS(
            f"Granted platform_admin to {email}" + (" (role created)" if created else "")
        ))