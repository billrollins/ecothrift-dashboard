from django.db import migrations, models


SETTINGS = {
    'truck_dispute_damaged_pct': (
        0.85, 'B-Stock dispute: the share of MSRP a damaged line is disputed at, and the most a partly damaged one can be.',
    ),
    'truck_dispute_retail_cut_pct': (
        0.30, "B-Stock dispute: our retail this far below the seller's MSRP means the listed item did not come.",
    ),
}


def seed_settings(apps, schema_editor):
    AppSetting = apps.get_model('core', 'AppSetting')
    for key, (value, description) in SETTINGS.items():
        AppSetting.objects.get_or_create(key=key, defaults={'value': value, 'description': description})


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0011_ai_model_prices'),
        ('inventory', '0136_product_pack_fields'),
    ]

    operations = [
        migrations.AddField(
            model_name='bstockdispute',
            name='removed_lines',
            field=models.JSONField(
                blank=True, default=list,
                help_text='Lines taken off this dispute: [{"manifest_row_id": 1, "issue": "missing"}].',
            ),
        ),
        migrations.AlterField(
            model_name='manifestrowdispute',
            name='reason',
            field=models.CharField(
                choices=[
                    ('did_not_come', 'Did not come'),
                    ('not_as_described', 'Not as described, significant'),
                    ('minor_difference', 'Not as described, minor'),
                    ('broken', 'Broken'),
                    ('bad_unsellable', 'Bad condition, cannot sell near normal price'),
                    ('bad_sellable', 'Bad condition, sells as is'),
                    ('wrong_item', 'Wrong item came'),
                    ('missing_parts', 'Missing parts'),
                    ('other', 'Other problem'),
                ],
                max_length=20,
            ),
        ),
        migrations.RunPython(seed_settings, migrations.RunPython.noop),
    ]
