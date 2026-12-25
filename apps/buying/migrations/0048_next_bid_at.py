from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('buying', '0047_similar_lots'),
    ]

    operations = [
        migrations.AddField(
            model_name='auction',
            name='next_bid_at',
            field=models.DateTimeField(blank=True, help_text='When B-Stock said so.', null=True),
        ),
    ]
