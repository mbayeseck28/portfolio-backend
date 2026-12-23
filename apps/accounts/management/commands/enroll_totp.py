"""Enrôlement TOTP hors ligne pour un compte staff.

Usage :
    python manage.py enroll_totp <username>            # QR ASCII + URI, puis code
    python manage.py enroll_totp <username> --no-input # affiche QR/URI sans confirmer

À utiliser quand l'enrôlement par l'interface est impossible (ex. compte
staff sans appareil, qui est refusé partout sauf sur setup/confirm).
"""

import getpass

import qrcode
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.services import (
    generate_backup_codes,
    get_or_create_unconfirmed_device,
    provisioning_uri,
)


class Command(BaseCommand):
    help = "Enrôle un appareil TOTP pour un compte staff (QR + codes de secours)."

    def add_arguments(self, parser):
        parser.add_argument("username", help="Compte staff à enrôler")
        parser.add_argument(
            "--no-input",
            action="store_true",
            help="Affiche le QR/URI sans demander de code de confirmation.",
        )

    def handle(self, *args, username, no_input, **options):
        User = get_user_model()
        try:
            user = User.objects.get(username=username, is_staff=True)
        except User.DoesNotExist:
            raise CommandError(f"Aucun compte staff nommé {username!r}.") from None

        device = get_or_create_unconfirmed_device(user)
        uri = provisioning_uri(device, user.username)

        qr = qrcode.QRCode(border=1)
        qr.add_data(uri)
        qr.print_ascii(out=self.stdout)
        self.stdout.write(f"\nURI otpauth : {uri}\n")

        if no_input:
            self.stdout.write(
                self.style.WARNING("Scannez le QR puis relancez sans --no-input pour confirmer.")
            )
            return

        code = getpass.getpass("Code à 6 chiffres affiché par l'appareil : ").strip()
        if not device.verify_token(code):
            raise CommandError("Code invalide — appareil non confirmé, réessayez.")

        device.confirmed = True
        device.save(update_fields=["confirmed"])

        codes = generate_backup_codes(user)
        self.stdout.write(self.style.SUCCESS("Appareil TOTP confirmé."))
        self.stdout.write("Codes de secours (usage unique, à conserver hors ligne) :")
        for c in codes:
            self.stdout.write(f"  {c}")
