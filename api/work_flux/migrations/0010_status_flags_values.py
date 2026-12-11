from django.db import migrations


# La semilla nunca toca filas existentes: los valores iniciales
# de las banderas solo pueden llegar a las bases vivas por aquí. Se filtra
# por nombre y grupo, así que un status que falte o esté en otro grupo
# simplemente no se toca.
BLOCKS_SELECTION = [("expired", "validation"), ("rejected", "validation")]
SHOW_WARNING = [
    ("proposed", "validation"),
    ("rejected", "validation"),
    ("need_reclassify", "validation"),
    ("expired", "validation"),
]
IS_DEFAULT = [
    ("proposed", "validation"),
    ("draft", "register"),
    ("empty", "location"),
]
FLAGS = {
    "blocks_selection": BLOCKS_SELECTION,
    "show_warning": SHOW_WARNING,
    "is_default": IS_DEFAULT,
}


def _set_flags(apps, value: bool) -> None:
    StatusControl = apps.get_model("work_flux", "StatusControl")
    for field, pairs in FLAGS.items():
        for name, group in pairs:
            StatusControl.objects.filter(name=name, group_id=group).update(
                **{field: value})


def set_flags(apps, schema_editor):
    _set_flags(apps, True)


def unset_flags(apps, schema_editor):
    _set_flags(apps, False)


class Migration(migrations.Migration):

    dependencies = [
        ("work_flux", "0009_status_flags"),
    ]

    operations = [
        migrations.RunPython(set_flags, unset_flags),
    ]
