from django.db import migrations, models

CHOICES = [
    ('unanswered', 'Sin responder'),
    ('same', 'Quedó igual'),
    ('changed', 'Cambió'),
    ('prior', 'Anterior a la pregunta'),
]


class Migration(migrations.Migration):

    dependencies = [
        ('source', '0038_delete_statushistory'),
    ]

    # El default del AddField solo llena las filas que ya existen: todas
    # quedan como «prior». El AlterField deja «unanswered» para las nuevas
    # y no toca la base (Django no guarda el default en la columna).
    operations = [
        migrations.AddField(
            model_name='mention',
            name='status_check',
            field=models.CharField(
                choices=CHOICES, default='prior', max_length=12,
                verbose_name='Revisión del estatus del proyecto'),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name='mention',
            name='status_check',
            field=models.CharField(
                choices=CHOICES, default='unanswered', max_length=12,
                verbose_name='Revisión del estatus del proyecto'),
        ),
    ]
