from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("source", "0039_mention_status_check"),
    ]

    operations = [
        migrations.AddField(
            model_name="article",
            name="pre_capture_meta",
            field=models.JSONField(blank=True, null=True),
        ),
    ]
