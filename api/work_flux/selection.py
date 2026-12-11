"""Qué entradas de catálogo se eligen sin reparo, según las banderas del
status de validación (``blocks_selection`` / ``show_warning``) y nunca
según su nombre.

Es el mismo criterio del selector del dashboard: una entrada sin status no
está bloqueada ni lleva aviso, así que también cuenta como elegible.
"""

from django.db.models import Q, QuerySet

CLEAN_VALIDATION = (
    Q(status_validation__isnull=True)
    | Q(status_validation__blocks_selection=False,
        status_validation__show_warning=False)
)


def choosable_without_warning(queryset: QuerySet) -> QuerySet:
    """Entradas que un capturista elegiría sin aviso: su status de
    validación ni bloquea la selección ni muestra aviso.

    Es el catálogo que se le ofrece a la IA y el que valida sus respuestas.
    """
    return queryset.filter(CLEAN_VALIDATION)
