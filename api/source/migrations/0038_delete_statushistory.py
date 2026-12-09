from django.db import migrations


class Migration(migrations.Migration):

    # Borra los cambios de estatus por mención después de volcarlos en
    # Project.status_log.
    dependencies = [
        ('source', '0037_remove_scrapedrecord_status'),
        ('project', '0013_fill_status_log'),
    ]

    operations = [
        migrations.DeleteModel(
            name='StatusHistory',
        ),
    ]
