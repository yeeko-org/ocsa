from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('project', '0014_remove_project_status_project'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='project',
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ('parent_project', models.F('id')), _negated=True),
                name='project_not_own_parent'),
        ),
    ]
