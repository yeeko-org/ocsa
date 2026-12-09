"""Cada campo de búsqueda de las colecciones existe en su modelo.

La base de las vistas busca por `name` y el panel del dashboard manda su
buscador a todas las colecciones: una vista cuyo modelo no tiene ese
campo responde 500 en cuanto llega `?q=`. El test recorre los dos
routers en vez de una lista a mano, para que una colección nueva quede
cubierta sin tocarlo. Vive en `work_flux` porque `api/` no es una app
instalada y el runner no descubriría tests ahí.
"""

from django.core.exceptions import FieldError
from django.test import SimpleTestCase
from rest_framework.filters import SearchFilter

import api.urls as main_urls
import api.views.catalogs.urls as catalog_urls

SEARCH_PREFIXES = '^=@$'


def searchable_viewsets():
    for prefix, router in (('', main_urls.router),
                           ('catalogs/', catalog_urls.router)):
        for url, viewset, _basename in router.registry:
            backends = getattr(viewset, 'filter_backends', None) or []
            if any(issubclass(b, SearchFilter) for b in backends):
                yield f'{prefix}{url}', viewset


class SearchFieldsTests(SimpleTestCase):

    def test_cada_campo_de_busqueda_existe_en_su_modelo(self):
        viewsets = list(searchable_viewsets())
        # Sin esto, un registro vacío pasaría sin revisar nada.
        self.assertGreater(len(viewsets), 20)
        for url, viewset in viewsets:
            queryset = getattr(viewset, 'queryset', None)
            with self.subTest(url=url):
                self.assertIsNotNone(
                    queryset, 'sin queryset de clase no se puede revisar')
                for field in getattr(viewset, 'search_fields', None) or []:
                    lookup = field.lstrip(SEARCH_PREFIXES).replace('.', '__')
                    try:
                        # Solo arma el filtro, no lo ejecuta: el
                        # FieldError sale al construirlo.
                        queryset.model.objects.filter(
                            **{f'{lookup}__icontains': 'x'})
                    except FieldError as error:
                        self.fail(f'{field}: {error}')
