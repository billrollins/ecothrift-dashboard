# Seed for the White Elephant specials (Dash Update #285). Its own migration: Postgres cannot add the new columns'
# index and write rows in one transaction ("pending trigger events").
import re

from django.db import migrations

DEAL = '2026 White Elephant'
# (code, receipt name, price, tag heading, tag type, cheeky, sort). Owner 2026-12-11: "X rated @ $5 ... Kids and
# Generic $5, $10, $20". Generic prints as FOR ANYONE on the tag (guessed, logged).
SEED = (
    ('WE-X5', 'X-White Elephant $5', '5.00', 'X-WHITE ELEPHANT', 'ADULTS 18+', True, 100),
    ('WE-K5', 'Kids White Elephant $5', '5.00', 'WHITE ELEPHANT', 'KIDS', False, 110),
    ('WE-K10', 'Kids White Elephant $10', '10.00', 'WHITE ELEPHANT', 'KIDS', False, 111),
    ('WE-K20', 'Kids White Elephant $20', '20.00', 'WHITE ELEPHANT', 'KIDS', False, 112),
    ('WE-G5', 'White Elephant $5', '5.00', 'WHITE ELEPHANT', 'FOR ANYONE', False, 120),
    ('WE-G10', 'White Elephant $10', '10.00', 'WHITE ELEPHANT', 'FOR ANYONE', False, 121),
    ('WE-G20', 'White Elephant $20', '20.00', 'WHITE ELEPHANT', 'FOR ANYONE', False, 122),
)
# The X-rated $5 boxes were a Pink tag button (added by hand, so its name is not known here). When exactly one active
# $5 button looks like it, WE-X5 takes over its order and the button goes off ("no longer on the pink tag button").
X_BUTTON = re.compile(r'(^|[^a-z])x([^a-z]|$)|x-?rated|adult|18\+', re.I)


def seed(apps, schema_editor):
    SpecialItem = apps.get_model('pos', 'SpecialItem')
    old_x = [r for r in SpecialItem.objects.filter(active=True, price='5.00', code__isnull=True) if X_BUTTON.search(r.name)]
    for code, name, price, band, kind, cheeky, sort in SEED:
        if SpecialItem.objects.filter(code=code).exists():
            continue
        SpecialItem.objects.create(
            name=name, price=price, taxable=True, deal=DEAL, code=code, tag_band=band, tag_type=kind,
            tag_cheeky=cheeky, on_button=False, sort=sort,
            purchase_order_id=old_x[0].purchase_order_id if code == 'WE-X5' and len(old_x) == 1 else None,
        )
    if len(old_x) == 1:
        old_x[0].on_button = False
        old_x[0].save(update_fields=['on_button'])


def unseed(apps, schema_editor):
    apps.get_model('pos', 'SpecialItem').objects.filter(code__in=[r[0] for r in SEED]).delete()




class Migration(migrations.Migration):

    dependencies = [
        ('pos', '0056_white_elephant'),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
