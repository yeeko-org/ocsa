"""Pasa el tipo de impacto «No Especificado» a «requiere reclasificarse».

En «original» no bloquea ni avisa, así que la IA lo recibiría en su
catálogo de tipos, que sigue las banderas del status. Sin la fila, o sin
el status destino, no hace nada; la reversa lo devuelve a «original».
"""

from django.db import migrations

NAME = "No Especificado"


def _move(apps, source: str | None, target: str) -> None:
    StatusControl = apps.get_model("work_flux", "StatusControl")
    ImpactType = apps.get_model("impact", "ImpactType")
    if not StatusControl.objects.filter(name=target).exists():
        return
    rows = ImpactType.objects.filter(name=NAME)
    if source:
        rows = rows.filter(status_validation_id=source)
    rows.update(status_validation_id=target)


def to_need_reclassify(apps, schema_editor):
    _move(apps, None, "need_reclassify")


def back_to_original(apps, schema_editor):
    _move(apps, "need_reclassify", "original")


class Migration(migrations.Migration):

    dependencies = [
        ("impact", "0005_impactgroup_help_text"),
        ("work_flux", "0010_status_flags_values"),
    ]

    operations = [
        migrations.RunPython(to_need_reclassify, back_to_original),
    ]
