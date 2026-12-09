"""La edición masiva reemplaza los muchos a muchos sin error 500.

`MassiveEdit.apply_massive` aplica los campos simples con `.update()`,
que rechaza los muchos a muchos: esos se reemplazan registro por
registro, dentro de la misma transacción. Se prueba sobre actores:
el serializador de su `massive_patch` no exige el nombre, así que el
payload lleva solo los campos editados, como lo manda el dashboard.
"""

from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APIClient

from actor.models import Actor
from classify.models import Belong
from profile_auth.models import User


class MassiveM2MTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.ejido, cls.comunidad, cls.colectivo = (
            Belong.objects.create(name=name, short_name=name)
            for name in ("Ejido", "Comunidad", "Colectivo"))
        cls.first = Actor.objects.create(name="Asamblea")
        cls.second = Actor.objects.create(name="Consejo")
        cls.untouched = Actor.objects.create(name="Frente")
        for actor in (cls.first, cls.second, cls.untouched):
            actor.belongs.set([cls.ejido])
        cls.editor = User.objects.create_user(
            username="capturista", password="x", full_editor=True)

    def _patch(self, payload):
        client = APIClient()
        client.force_authenticate(self.editor)
        ids = [self.first.pk, self.second.pk]
        url = reverse("actor-massive-patch", args=[self.first.pk])
        return client.patch(
            url, {"elems_ids": ids, **payload}, format="json")

    def test_reemplaza_el_muchos_a_muchos_y_el_campo_simple(self):
        response = self._patch({
            "belongs": [self.comunidad.pk, self.colectivo.pk],
            "geo_reach": "regional",
        })
        self.assertEqual(response.status_code, 200, response.data)
        expected = {self.comunidad.pk, self.colectivo.pk}
        for actor in (self.first, self.second):
            actor.refresh_from_db()
            self.assertEqual(
                set(actor.belongs.values_list("pk", flat=True)), expected)
            self.assertEqual(actor.geo_reach, "regional")
        self.untouched.refresh_from_db()
        self.assertEqual(
            list(self.untouched.belongs.values_list("pk", flat=True)),
            [self.ejido.pk])
        self.assertIsNone(self.untouched.geo_reach)

    def test_una_lista_vacia_vacia_el_muchos_a_muchos(self):
        response = self._patch({"belongs": [], "geo_reach": "local"})
        self.assertEqual(response.status_code, 200, response.data)
        for actor in (self.first, self.second):
            actor.refresh_from_db()
            self.assertFalse(actor.belongs.exists())
            self.assertEqual(actor.geo_reach, "local")
