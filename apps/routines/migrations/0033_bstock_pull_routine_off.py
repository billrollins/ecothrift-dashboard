# #320: the daily buying round (apps/buying/services/daily_buying.py) does what the "Pull B-Stock manifests" routine
# asked the owner to do by hand each day (90 of its 93 runs were missed). Switched off, not deleted: the Routines page
# turns it on again.
from django.db import migrations

KIND = 'bstock_pull'


def off(apps, schema_editor):
    apps.get_model('routines', 'Routine').objects.filter(kind=KIND).update(is_active=False)


def on(apps, schema_editor):
    apps.get_model('routines', 'Routine').objects.filter(kind=KIND).update(is_active=True)


class Migration(migrations.Migration):

    dependencies = [
        ('routines', '0032_restroom_rotation'),
    ]

    operations = [migrations.RunPython(off, on)]
