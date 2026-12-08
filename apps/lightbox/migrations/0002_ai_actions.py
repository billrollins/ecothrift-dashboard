"""Dash #264, owner 2026-12-08: the Light box test's two rows in Settings > AI.

- LIGHTBOX_MATCH: the cheap, fast vision model that reads the photos and picks the candidate. It names Haiku 5.5
  with thinking off when that model is on file: the Fast tier's Spark Contributor took 13 to 22 seconds a call on
  this read (timed 2026-12-08), Haiku 5 to 7, and a person is standing at the light box waiting on it.
- LIGHTBOX_CHECK: the second look an unsure answer goes up to. The house ladder puts it on Sonnet 5.5 at medium
  effort; the row takes that model when it is on file, else it follows its tier and the code's own default.
"""
from django.db import migrations

MATCH_MODEL = 'claude-haiku-5-5'
CHECK_MODEL = 'claude-sonnet-5-5'


def seed(apps, schema_editor):
    AiAction = apps.get_model('core', 'AiAction')
    AiModel = apps.get_model('core', 'AiModel')
    AiAction.objects.get_or_create(purpose='LIGHTBOX_MATCH', defaults={
        'label': 'Light box: read and match',
        'description': ('Processing > Light box: reads the photos of one item (brand, model, the product vector text, '
                        'every code in view), then picks which manifest line or product on file it is.'),
        'workspace': 'Processing', 'page': 'Light box', 'modality': 'text', 'tier': 'fast', 'effort': 'off',
        'model': AiModel.objects.filter(slug=MATCH_MODEL, status='active').first(),
    })
    AiAction.objects.get_or_create(purpose='LIGHTBOX_CHECK', defaults={
        'label': 'Light box: second look',
        'description': ('Processing > Light box: decides again when the first answer is unsure (low confidence, or '
                        'it asked for another photo). Only unsure items reach it.'),
        'workspace': 'Processing', 'page': 'Light box', 'modality': 'text', 'tier': 'standard', 'effort': 'medium',
        'model': AiModel.objects.filter(slug=CHECK_MODEL, status='active').first(),
    })


def unseed(apps, schema_editor):
    apps.get_model('core', 'AiAction').objects.filter(purpose__in=['LIGHTBOX_MATCH', 'LIGHTBOX_CHECK']).delete()


class Migration(migrations.Migration):

    dependencies = [('lightbox', '0001_initial'), ('core', '0023_product_from_page_action')]

    operations = [migrations.RunPython(seed, unseed)]
