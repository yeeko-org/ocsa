from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("classify", "0009_indigenousgroup_states"),
        # actor.Interest holds the FK to InterestSubtype: it goes first.
        ("actor", "0010_delete_interest"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="participanttype",
            name="required_interests",
        ),
        migrations.DeleteModel(
            name="InterestSubtype",
        ),
        migrations.DeleteModel(
            name="InterestType",
        ),
        migrations.DeleteModel(
            name="InterestGroup",
        ),
    ]
