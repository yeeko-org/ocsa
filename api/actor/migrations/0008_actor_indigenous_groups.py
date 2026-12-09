"""Actor.indigenous_group (FK) pasa a Actor.indigenous_groups (M2M).

El FK se borra en la 0009: en PostgreSQL, alterar la tabla en la misma
transacción que acaba de escribir filas falla por eventos de trigger
pendientes.

Cada actor conserva su pueblo. Los actores de las entradas compuestas del
catálogo («Mixe; Zapoteca; iKoot»…) reciben en cambio cada uno de los
pueblos del INPI que la compuesta nombra, y la compuesta se borra.
Compuestas y destinos se buscan por nombre, no por id, porque
los ids de producción pueden diferir de los de la copia local; si falta
alguno, la migración se detiene.

La reversa devuelve al FK a los actores con un solo pueblo; los que
quedaron con varios se quedan sin pueblo, y las compuestas no se recrean.
"""

from django.db import migrations, models


# Entrada compuesta → [(fragmento del nombre, pueblo oficial del INPI)].
# El fragmento no se usa: documenta de dónde sale cada destino.
COMPOSITE_SPLITS = {
    "Mazahua; Mixteco; Otomí; Purépecha; Kumiai": [
        ("Mazahua", "Jñatjo (Mazahua)"),
        ("Mixteco", "Ñuu Savi (Mixteco)"),
        ("Otomí", "Hñähñu (Otomí)"),
        ("Purépecha", "P'urhépecha (Tarasco)"),
        ("Kumiai", "Kumiai"),
    ],
    "Mixe; Zapoteca; iKoot": [
        ("Mixe", "Ayuuk (Mixe)"),
        ("Zapoteca", "Binnizá (Zapoteco)"),
        ("iKoot", "Ikoots (Huave)"),
    ],
    "Maya y Chol": [
        ("Maya", "Maya"),
        ("Chol", "Ch'ol"),
    ],
    "Chatino; Chontal; Cuicateco; Ikoots; Mixe; Mixteco; Zapoteco": [
        ("Chatino", "Cha' jna'a (Chatino)"),
        ("Chontal", "Chontal de Oaxaca"),
        ("Cuicateco", "Ñoo Dibaku (Cuicateco)"),
        ("Ikoots", "Ikoots (Huave)"),
        ("Mixe", "Ayuuk (Mixe)"),
        ("Mixteco", "Ñuu Savi (Mixteco)"),
        ("Zapoteco", "Binnizá (Zapoteco)"),
    ],
    ("Chontal, chatino, zapoteco, ñu saavi, mazateco, chinanteco, zoque y "
     "otomíes"): [
        ("Chontal", "Chontal de Oaxaca"),
        ("chatino", "Cha' jna'a (Chatino)"),
        ("zapoteco", "Binnizá (Zapoteco)"),
        ("ñu saavi", "Ñuu Savi (Mixteco)"),
        ("mazateco", "Nashinanda'a (Mazateco)"),
        ("chinanteco", "Tsa köwï (Chinanteco)"),
        ("zoque", "Angpøn (Zoque)"),
        ("otomíes", "Hñähñu (Otomí)"),
    ],
}


def resolve_splits(IndigenousGroup) -> dict:
    """{id de la compuesta: [ids de sus pueblos oficiales]}."""
    # Hay nombres heredados con espacios de sobra («Guarijíos »).
    composites = {
        g.name.strip(): g.id
        for g in IndigenousGroup.objects.filter(is_official=False)}
    officials = dict(IndigenousGroup.objects.filter(
        is_official=True).values_list("name", "id"))
    missing = [n for n in COMPOSITE_SPLITS if n not in composites]
    missing += sorted({
        target for pairs in COMPOSITE_SPLITS.values()
        for _, target in pairs if target not in officials})
    if missing:
        raise RuntimeError(
            "Migración actor 0008: no se encontraron en IndigenousGroup: "
            + "; ".join(f"«{n}»" for n in missing))
    return {
        composites[name]: [officials[target] for _, target in pairs]
        for name, pairs in COMPOSITE_SPLITS.items()}


def copy_to_m2m(apps, schema_editor):
    Actor = apps.get_model("actor", "Actor")
    IndigenousGroup = apps.get_model("classify", "IndigenousGroup")
    Through = Actor.indigenous_groups.through
    # Una base recién creada (la de los tests) no tiene catálogo que
    # repartir; con catálogo, toda compuesta y todo destino deben existir.
    if not IndigenousGroup.objects.exists():
        return
    splits = resolve_splits(IndigenousGroup)

    rows = []
    for actor_id, group_id in Actor.objects.filter(
            indigenous_group__isnull=False).values_list(
                "id", "indigenous_group_id"):
        for target_id in splits.get(group_id, [group_id]):
            rows.append(Through(
                actor_id=actor_id, indigenousgroup_id=target_id))
    Through.objects.bulk_create(rows)
    # El FK es CASCADE: sin vaciarlo, borrar la compuesta borraría sus
    # actores.
    Actor.objects.filter(indigenous_group_id__in=list(splits)).update(
        indigenous_group=None)
    IndigenousGroup.objects.filter(id__in=list(splits)).delete()


def copy_back_to_fk(apps, schema_editor):
    Actor = apps.get_model("actor", "Actor")
    Through = Actor.indigenous_groups.through
    by_actor = {}
    for actor_id, group_id in Through.objects.values_list(
            "actor_id", "indigenousgroup_id"):
        by_actor.setdefault(actor_id, []).append(group_id)
    for actor_id, group_ids in by_actor.items():
        if len(group_ids) == 1:
            Actor.objects.filter(id=actor_id).update(
                indigenous_group_id=group_ids[0])


class Migration(migrations.Migration):

    dependencies = [
        ("actor", "0007_actores_sin_estatus_a_original"),
        ("classify", "0009_indigenousgroup_states"),
    ]

    operations = [
        # Libera el related_name «actors» para el M2M mientras conviven.
        migrations.AlterField(
            model_name="actor",
            name="indigenous_group",
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=models.deletion.CASCADE, related_name="+",
                to="classify.indigenousgroup"),
        ),
        migrations.AddField(
            model_name="actor",
            name="indigenous_groups",
            field=models.ManyToManyField(
                blank=True, related_name="actors",
                to="classify.indigenousgroup",
                verbose_name="Pueblos indígenas"),
        ),
        migrations.RunPython(copy_to_m2m, copy_back_to_fk),
    ]
