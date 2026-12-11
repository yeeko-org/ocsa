from django.db import migrations


# La coincidencia por nombre se hace una sola vez; desde aquí la fuente es
# la bandera, editable en el admin.
def set_show_victims(apps, schema_editor):
    EventGroup = apps.get_model("event", "EventGroup")
    EventGroup.objects.filter(name__icontains="violencia").update(
        show_victims=True)


def unset_show_victims(apps, schema_editor):
    EventGroup = apps.get_model("event", "EventGroup")
    EventGroup.objects.filter(name__icontains="violencia").update(
        show_victims=False)


class Migration(migrations.Migration):

    dependencies = [
        ("event", "0020_eventgroup_show_victims"),
    ]

    operations = [
        migrations.RunPython(set_show_victims, unset_show_victims),
    ]
