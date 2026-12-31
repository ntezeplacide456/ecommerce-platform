from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import User
from apps.authorization.models import PlatformRole


class Command(BaseCommand):
    help = "Grant full platform permissions to a user by email."

    def add_arguments(self, parser):
        parser.add_argument("email", type=str)

    @transaction.atomic
    def handle(self, *args, **options):
        email = options["email"]
        user = User.objects.filter(email__iexact=email).first()
        if not user:
            self.stderr.write(f"No user with email {email}")
            return

        call_command("seed_permissions")
        role = PlatformRole.objects.get(name=PlatformRole.Name.PLATFORM_ADMINISTRATOR)

        # Migrate users from the legacy, non-choice "platform_admin" role.
        legacy_role = PlatformRole.objects.filter(name="platform_admin").first()
        if legacy_role:
            role.users.add(*legacy_role.users.all())
            legacy_role.delete()

        role.users.add(user)
        self.stdout.write(
            self.style.SUCCESS(f"Granted platform access to {user.email}.")
        )
