from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("actor", "0009_remove_actor_indigenous_group"),
    ]

    operations = [
        migrations.DeleteModel(
            name="Interest",
        ),
    ]
