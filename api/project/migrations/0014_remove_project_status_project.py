from django.db import migrations


class Migration(migrations.Migration):

    # StatusHistory también apuntaba al catálogo: se borra antes.
    dependencies = [
        ('project', '0013_fill_status_log'),
        ('source', '0038_delete_statushistory'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='project',
            name='status_project',
        ),
        migrations.DeleteModel(
            name='StatusProject',
        ),
    ]
