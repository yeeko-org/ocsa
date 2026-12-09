from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("actor", "0008_actor_indigenous_groups"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="actor",
            name="indigenous_group",
        ),
    ]
