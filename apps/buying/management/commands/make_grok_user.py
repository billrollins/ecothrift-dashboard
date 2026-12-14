"""
Grok Bot's own Dash login (Dash #321). Safe to run twice: the second run changes nothing.

    python manage.py make_grok_user

Makes a staff login (username = settings.GROK_INTAKE_USER, default ``grokbot``) at the Employee
level with a permission exception: Buying at Work, every other area None. It has no employee
record (no schedule, time clock or payroll).

**Token only** (Mainline's call, 2026-12-14): the login cannot sign in to Dash's screens. It has
no password, and its address (``grokbot@dash.invalid`` unless ``--email`` is given) can receive no
mail, so no reset link can reach anyone. Do not give it a real address or a password until the
server refuses the other areas by itself (permissions phase 1 only hides them in the menus).
Files sent with the intake token are logged under this login. Nothing here is ever the owner's
sign-in.
"""
from __future__ import annotations

from django.conf import settings
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts import capabilities as cat
from apps.accounts.models import AccessSet, User
from apps.accounts.services import access

NOTE = 'Grok Bot: Buying only'
NO_MAIL = 'grokbot@dash.invalid'  # .invalid never resolves: no reset mail can land


class Command(BaseCommand):
    help = "Make Grok Bot's own staff login: token only, Buying only, no password, no employee record."

    def add_arguments(self, parser) -> None:
        parser.add_argument('--email', default=NO_MAIL, help='Leave out: the default address can receive no mail (token only).')

    def handle(self, *args, **options):
        username = (getattr(settings, 'GROK_INTAKE_USER', '') or '').strip().lower()
        if not username:
            raise CommandError('GROK_INTAKE_USER is blank.')
        email = User.objects.normalize_email(options['email'].strip())
        with transaction.atomic():
            user = User.objects.filter(username=username).first()
            if user is None:
                if User.objects.filter(email__iexact=email).exists():
                    raise CommandError('That email already belongs to another login. Give Grok Bot its own address.')
                user = User.objects.create_user(email, 'Grok', 'Bot', password=None, username=username, is_staff=True)
                made = True
            else:
                made = False
                if user.is_superuser:
                    raise CommandError(f'"{username}" is an owner login. Grok Bot never uses the owner sign-in.')
            user.groups.add(Group.objects.get_or_create(name='Employee')[0])
            areas = {
                area: {'step': cat.WORK if area == 'buying' else cat.NONE, 'note': NOTE}
                for area in cat.AREA_IDS
            }
            access.save_layer(kind=AccessSet.KIND_PERSON, actor=None, areas=areas, user=user)
        self.stdout.write(
            f"{'Made' if made else 'Already there'}: login \"{username}\" (id {user.pk}), Employee level, "
            f"Buying at Work, every other area None, {'no password (token only)' if not user.has_usable_password() else 'has a password'}."
        )
