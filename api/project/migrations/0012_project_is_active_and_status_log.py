from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('project', '0011_rename_alternative_name_project_alternative_names'),
    ]

    operations = [
        migrations.AddField(
            model_name='project',
            name='is_active',
            field=models.BooleanField(
                blank=True, null=True, verbose_name='Está activo'),
        ),
        migrations.AddField(
            model_name='project',
            name='status_updated_at',
            field=models.DateField(
                blank=True, editable=False, null=True,
                verbose_name='Última actualización del estatus'),
        ),
        migrations.AddField(
            model_name='project',
            name='status_log',
            field=models.JSONField(
                blank=True, default=dict, editable=False,
                verbose_name='Estatus anteriores (referencia)'),
        ),
    ]
