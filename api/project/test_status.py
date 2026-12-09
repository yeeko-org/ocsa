"""El estatus del proyecto como un solo campo, `is_active`.

Dos cosas: el volcado único del estatus anterior en `status_log`
(migración project 0013) y la regla de la fecha: `status_updated_at` la
pone el servidor solo cuando `is_active` cambia, y un estatus ya
definido no vuelve a nulo.
"""
import datetime

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from profile_auth.models import User
from project.models import IS_ACTIVE_LOCKED_MSG, Project

BEFORE = [
    ("project", "0012_project_is_active_and_status_log"),
    ("source", "0037_remove_scrapedrecord_status"),
]
AFTER = [("project", "0013_fill_status_log")]


class StatusLogMigrationTests(TransactionTestCase):

    def migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.migrate(targets)
        executor.loader.build_graph()
        return executor.loader.project_state(targets).apps

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_el_volcado_guarda_una_sola_fecha_por_registro(self):
        apps = self.migrate(BEFORE)
        Project = apps.get_model("project", "Project")
        StatusProject = apps.get_model("project", "StatusProject")
        Source = apps.get_model("source", "Source")
        Note = apps.get_model("source", "Note")
        StatusHistory = apps.get_model("source", "StatusHistory")

        active = StatusProject.objects.create(name="Activo")
        suspended = StatusProject.objects.create(name="Suspendido")
        planned = StatusProject.objects.create(name="Planeado")
        source = Source.objects.create(name="La Jornada")

        own_only = Project.objects.create(
            name="Presa", status_project=active)
        with_history = Project.objects.create(name="Tren")
        empty = Project.objects.create(name="Mina")

        # El Mention histórico hereda `comments` de CommentsMixin (0001 lo
        # declara como base) aunque 0029 borró la columna: va por SQL.
        def mention_on(date, title):
            note = Note.objects.create(
                title=title, source=source, date=date)
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO source_mention (filled, note_id, project_id)"
                    " VALUES (false, %s, %s) RETURNING id",
                    [note.id, with_history.id])
                return cursor.fetchone()[0], note.id

        old, old_note = mention_on(datetime.date(2019, 5, 1), "Nota vieja")
        mid, mid_note = mention_on(datetime.date(2021, 3, 10), "Nota media")
        new, new_note = mention_on(datetime.date(2024, 1, 20), "Nota nueva")
        # Fecha propia: gana sobre la de su nota.
        StatusHistory.objects.create(
            mention_id=old, status_project=planned,
            date=datetime.date(2018, 2, 2))
        # Sin fecha propia: toma la de su nota.
        StatusHistory.objects.create(mention_id=mid, status_project=active)
        StatusHistory.objects.create(mention_id=new, status_project=suspended)
        # Sin estatus: se omite.
        StatusHistory.objects.create(
            mention_id=new, date=datetime.date(2025, 1, 1))

        apps = self.migrate(AFTER)
        Project = apps.get_model("project", "Project")
        logs = dict(Project.objects.values_list("name", "status_log"))

        self.assertEqual(
            logs["Presa"], {"project_status": "Activo", "mentions": []})
        self.assertEqual(logs["Tren"], {
            "project_status": None,
            "mentions": [
                {"status": "Suspendido", "date": "2024-01-20",
                 "note": new_note, "note_title": "Nota nueva"},
                {"status": "Activo", "date": "2021-03-10",
                 "note": mid_note, "note_title": "Nota media"},
                {"status": "Planeado", "date": "2018-02-02",
                 "note": old_note, "note_title": "Nota vieja"},
            ],
        })
        self.assertEqual(logs["Mina"], {})
        self.assertFalse(
            Project.objects.filter(is_active__isnull=False).exists())
        self.assertEqual(
            {own_only.id, with_history.id, empty.id},
            set(Project.objects.values_list("id", flat=True)))


class StatusDateTests(TestCase):

    def setUp(self):
        self.today = timezone.localdate()
        self.project = Project.objects.create(name="Tren Maya")

    def reload(self) -> Project:
        return Project.objects.get(pk=self.project.pk)

    def set_date(self, date):
        Project.objects.filter(pk=self.project.pk)\
            .update(status_updated_at=date)

    def test_sin_cambio_no_hay_fecha(self):
        self.assertIsNone(self.project.status_updated_at)
        project = self.reload()
        project.name = "Tren Maya, tramo 5"
        project.save()
        self.assertIsNone(self.reload().status_updated_at)

        project = self.reload()
        project.is_active = True
        project.save()
        old = datetime.date(2020, 1, 1)
        self.set_date(old)
        project = self.reload()
        project.is_active = True
        project.save()
        self.assertEqual(self.reload().status_updated_at, old)

    def test_de_nulo_a_valor_y_de_valor_a_otro_ponen_fecha(self):
        project = self.reload()
        project.is_active = True
        project.save()
        self.assertEqual(self.reload().status_updated_at, self.today)

        self.set_date(datetime.date(2020, 1, 1))
        project = self.reload()
        project.is_active = False
        project.save()
        self.assertEqual(self.reload().status_updated_at, self.today)

    def test_update_fields_con_y_sin_is_active(self):
        project = self.reload()
        project.is_active = True
        project.name = "Otro nombre"
        project.save(update_fields=["name"])
        project = self.reload()
        self.assertIsNone(project.is_active)
        self.assertIsNone(project.status_updated_at)

        project.is_active = True
        project.save(update_fields=["is_active"])
        self.assertEqual(self.reload().status_updated_at, self.today)

    def test_el_servidor_rechaza_volver_a_nulo(self):
        user = User.objects.create_user(
            username="capturista", password="x", full_editor=True)
        client = APIClient()
        client.force_authenticate(user)
        url = reverse("project-detail", args=[self.project.pk])

        res = client.patch(url, {"is_active": True}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status_updated_at"], str(self.today))

        res = client.patch(url, {"is_active": None}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.data["is_active"], [IS_ACTIVE_LOCKED_MSG])
        self.assertTrue(self.reload().is_active)

        res = client.patch(url, {"is_active": False}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(self.reload().is_active)
