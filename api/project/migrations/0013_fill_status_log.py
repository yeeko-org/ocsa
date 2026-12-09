"""Vuelca el estatus anterior a `is_active` en `Project.status_log`.

Dos fuentes independientes: el estatus que se le puso a mano al
proyecto (`status_project`) y los cambios de estatus registrados en las
menciones (`StatusHistory`). Se guardan como texto, porque el catálogo
desaparece en las migraciones siguientes. `is_active` no se toca: todos
arrancan en nulo.

Forma:
    {"project_status": "Activo" | None,
     "mentions": [{"status", "date", "note", "note_title"}]}

Cada registro lleva una sola fecha: la suya o, si no la tiene, la de su
nota; queda nula solo cuando faltan las dos. Van de la más reciente a la
más antigua. Las filas sin estatus se omiten, y el proyecto sin nada que
volcar queda con `{}`.
"""
from django.db import migrations

UNDATED = '0000-00-00'


def build_logs(apps) -> dict:
    Project = apps.get_model('project', 'Project')
    StatusHistory = apps.get_model('source', 'StatusHistory')

    logs: dict[int, dict] = {}
    own = Project.objects.filter(status_project__isnull=False)\
        .values_list('id', 'status_project__name')
    for project_id, name in own:
        logs[project_id] = {'project_status': name, 'mentions': []}

    rows = StatusHistory.objects.filter(status_project__isnull=False)\
        .values(
            'id', 'date', 'status_project__name', 'mention__project_id',
            'mention__note_id', 'mention__note__date',
            'mention__note__title')
    for row in rows:
        log = logs.setdefault(
            row['mention__project_id'],
            {'project_status': None, 'mentions': []})
        date = row['date'] or row['mention__note__date']
        log['mentions'].append({
            'status': row['status_project__name'],
            'date': date.isoformat() if date else None,
            'note': row['mention__note_id'],
            'note_title': row['mention__note__title'],
            '_id': row['id'],
        })

    for log in logs.values():
        log['mentions'].sort(
            key=lambda m: (m['date'] or UNDATED, m['_id']),
            reverse=True)
        for mention in log['mentions']:
            del mention['_id']
    return logs


def fill_status_log(apps, schema_editor):
    Project = apps.get_model('project', 'Project')
    logs = build_logs(apps)
    projects = list(Project.objects.filter(id__in=logs.keys()).only('id'))
    for project in projects:
        project.status_log = logs[project.id]
    Project.objects.bulk_update(projects, ['status_log'], batch_size=500)


class Migration(migrations.Migration):

    dependencies = [
        ('project', '0012_project_is_active_and_status_log'),
        ('source', '0037_remove_scrapedrecord_status'),
    ]

    operations = [
        migrations.RunPython(fill_status_log, migrations.RunPython.noop),
    ]
