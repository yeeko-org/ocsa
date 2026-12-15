"""Cadena de padres de un modelo que cuelga de sí mismo por un FK."""
from django.db import models


def ancestor_ids(
        model: type[models.Model], start_id: int | None,
        field_name: str) -> list[int]:
    """Ids desde `start_id` (incluido) hacia arriba por `field_name`.

    Se detiene al repetir un id: la base puede traer ya un ciclo ajeno y
    el recorrido tiene que terminar igual.
    """
    attname = model._meta.get_field(field_name).attname
    chain: list[int] = []
    current = start_id
    while current is not None and current not in chain:
        chain.append(current)
        current = model.objects.filter(pk=current)\
            .values_list(attname, flat=True).first()
    return chain
