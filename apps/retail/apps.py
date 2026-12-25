from django.apps import AppConfig


class RetailConfig(AppConfig):
    """Retail's Needs attention list and AI choose (owner 2026-12-24): what sat 30 days at one Price goes to THE BINS or
    gets a new Price. Items change only through ``services/moves.py``; the one table here is the picks."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.retail'
    verbose_name = 'Retail'
