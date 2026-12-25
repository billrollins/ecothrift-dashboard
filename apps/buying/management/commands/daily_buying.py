"""The daily buying round: B-Stock orders in, preprocess them, pull manifests, review the live lots.

    python manage.py daily_buying          # the whole round now
    python manage.py daily_buying --due    # what the hourly Scheduler does: the round once a day, else lots only
"""
from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.buying.services import daily_buying


class Command(BaseCommand):
    help = "B-Stock orders in, preprocess them, pull manifests, review the live lots."

    def add_arguments(self, parser) -> None:
        parser.add_argument('--due', action='store_true', help='Once a day from 6 AM; other times only review the lots.')

    def handle(self, *args, **options) -> None:
        if options['due']:
            self.stdout.write(daily_buying.run_due())
            return
        run = daily_buying.run_now()
        for name, step in run.steps.items():
            self.stdout.write(f"{name}: {step.get('status')} - {step.get('text')}")
            for note in step.get('notes') or []:
                self.stdout.write(f'    {note}')
