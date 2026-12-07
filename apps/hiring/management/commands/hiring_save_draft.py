"""Save an email draft on an application (Dash #250), for a prod one-off. Nothing is sent: staff open it on the
applicant page, edit, send or delete.

    python manage.py hiring_save_draft <application id> --file email.txt
    heroku run --no-tty -a ecothrift-dashboard "python manage.py hiring_save_draft <id>" < email.txt

The words: a first line ``Subject: ...``, then the message (or ``--subject``). ``--text`` adds a short text.
"""
from __future__ import annotations

import sys

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


def split_words(raw: str, subject: str = '') -> tuple[str, str]:
    """``Subject: ...`` on the first line (unless given), the rest is the message."""
    lines = raw.replace('\r\n', '\n').strip().split('\n')
    if not subject and lines and lines[0].lower().startswith('subject:'):
        subject = lines[0].split(':', 1)[1].strip()
        lines = lines[1:]
    return subject.strip(), '\n'.join(lines).strip()


class Command(BaseCommand):
    help = 'Save an email draft on an application (nothing is sent).'

    def add_arguments(self, parser):
        parser.add_argument('application', type=int)
        parser.add_argument('--file', help='The words (default: standard input).')
        parser.add_argument('--subject', default='')
        parser.add_argument('--text', default='', help='A short text to send with it (optional).')
        parser.add_argument('--by', default='', help='Email of the staff user it is saved as (optional).')

    def handle(self, *args, **opts):
        from apps.hiring import reply
        from apps.hiring.models import Application

        application = Application.objects.filter(pk=opts['application']).first()
        if application is None:
            raise CommandError(f'No application {opts["application"]}.')
        if opts['file']:
            with open(opts['file'], encoding='utf-8') as f:
                raw = f.read()
        else:
            raw = sys.stdin.read()
        subject, body = split_words(raw, opts['subject'])
        by = get_user_model().objects.filter(email__iexact=opts['by']).first() if opts['by'] else None
        draft = reply.save_draft(application, subject=subject, body=body, text=opts['text'], by=by)
        self.stdout.write(f'Saved draft {draft.pk} for {application.first_name} {application.last_name} '
                          f'(application {application.pk}): {draft.subject}')
