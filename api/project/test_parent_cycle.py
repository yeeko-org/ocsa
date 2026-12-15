"""Un proyecto no puede agruparse en un ciclo.

El editor del dashboard guarda el agrupador con `PATCH /api/project/<id>/`;
la regla vive en `Project.parent_cycle_error` y la aplica el serializador.
Agrupar en varios niveles sí se permite.
"""
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from profile_auth.models import User
from project.models import Project


class ParentCycleTests(TestCase):

    def test_el_editor_rechaza_ciclos_y_acepta_varios_niveles(self):
        client = APIClient()
        client.force_authenticate(User.objects.create_user(
            username="capturista", password="x", full_editor=True))
        a = Project.objects.create(name="Corredor")
        b = Project.objects.create(name="Tramo", parent_project=a)
        c = Project.objects.create(name="Estación")

        def group(project, parent):
            return client.patch(
                reverse("project-detail", args=[project.pk]),
                {"parent_project": parent.pk}, format="json")

        res = group(c, b)
        self.assertEqual(res.status_code, 200)

        for project, parent in ((a, b), (a, c), (a, a)):
            with self.subTest(project=project.name, parent=parent.name):
                res = group(project, parent)
                self.assertEqual(res.status_code, 400)
                self.assertIn("parent_project", res.json())
        a.refresh_from_db()
        self.assertIsNone(a.parent_project_id)
