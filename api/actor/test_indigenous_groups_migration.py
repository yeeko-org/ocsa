"""El paso del pueblo indígena del actor de FK a muchos a muchos.

Migración actor 0008: cada actor conserva su pueblo, los actores de las
entradas compuestas del catálogo reciben cada pueblo que la compuesta
nombra y la compuesta se borra. Corre con un `MigrationExecutor` de la
0007 a la 0008 sobre un `TransactionTestCase` que al final vuelve a las
hojas del grafo.
"""
import importlib

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

migration = importlib.import_module(
    "actor.migrations.0008_actor_indigenous_groups")
COMPOSITE_SPLITS = migration.COMPOSITE_SPLITS

BEFORE = [
    ("actor", "0007_actores_sin_estatus_a_original"),
    ("classify", "0009_indigenousgroup_states"),
]
AFTER = [("actor", "0008_actor_indigenous_groups")]
TARGETS = sorted({
    target for pairs in COMPOSITE_SPLITS.values() for _, target in pairs})


class IndigenousGroupsMigrationTests(TransactionTestCase):

    def migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.migrate(targets)
        executor.loader.build_graph()
        return executor.loader.project_state(targets).apps

    def tearDown(self):
        # Un catálogo incompleto que dejó la migración a medias haría
        # tronar el regreso a las hojas; la tabla existe en todo estado.
        with connection.cursor() as cursor:
            cursor.execute("TRUNCATE classify_indigenousgroup CASCADE")
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def seed_catalog(self, apps, skip=()):
        Group = apps.get_model("classify", "IndigenousGroup")
        for name in TARGETS:
            if name not in skip:
                Group.objects.create(name=name, is_official=True)
        composites = {}
        for i, name in enumerate(COMPOSITE_SPLITS):
            if name in skip:
                continue
            # Hay nombres heredados con espacios de sobra.
            stored = name + (" " if i == 0 else "")
            composites[name] = Group.objects.create(name=stored)
        return composites

    def groups_of(self, Actor, actor_id):
        return sorted(Actor.objects.get(id=actor_id).indigenous_groups
                      .values_list("name", flat=True))

    def test_reparte_las_compuestas_y_conserva_lo_demas(self):
        apps = self.migrate(BEFORE)
        Group = apps.get_model("classify", "IndigenousGroup")
        Actor = apps.get_model("actor", "Actor")
        composites = self.seed_catalog(apps)
        plain = Group.objects.create(name="Pueblo no especificado")
        maya = Group.objects.get(name="Maya")
        a_plain = Actor.objects.create(name="plain", indigenous_group=plain)
        a_maya = Actor.objects.create(name="maya", indigenous_group=maya)
        a_none = Actor.objects.create(name="none")
        a_comp = {
            name: Actor.objects.create(name=name, indigenous_group=group)
            for name, group in composites.items()}

        apps = self.migrate(AFTER)
        Group = apps.get_model("classify", "IndigenousGroup")
        Actor = apps.get_model("actor", "Actor")

        self.assertEqual(Actor.objects.count(), 3 + len(a_comp))
        self.assertEqual(
            self.groups_of(Actor, a_plain.id), ["Pueblo no especificado"])
        self.assertEqual(self.groups_of(Actor, a_maya.id), ["Maya"])
        self.assertEqual(self.groups_of(Actor, a_none.id), [])
        for name, actor in a_comp.items():
            with self.subTest(composite=name):
                want = sorted({t for _, t in COMPOSITE_SPLITS[name]})
                self.assertEqual(self.groups_of(Actor, actor.id), want)
        self.assertFalse(Group.objects.filter(
            id__in=[g.id for g in composites.values()]).exists())
        # Incluida la que se guardó con un espacio al final.
        first = next(iter(COMPOSITE_SPLITS))
        self.assertFalse(Group.objects.filter(
            name__startswith=first).exists())

    def test_falta_una_compuesta_y_se_detiene(self):
        missing = "Maya y Chol"
        self.seed_catalog(self.migrate(BEFORE), skip=[missing])
        with self.assertRaisesRegex(RuntimeError, f"«{missing}»"):
            self.migrate(AFTER)

    def test_falta_un_destino_y_se_detiene(self):
        missing = "Kumiai"
        self.seed_catalog(self.migrate(BEFORE), skip=[missing])
        with self.assertRaisesRegex(RuntimeError, f"«{missing}»"):
            self.migrate(AFTER)

    def test_un_catalogo_vacio_no_hace_nada(self):
        apps = self.migrate(BEFORE)
        actor = apps.get_model("actor", "Actor").objects.create(name="none")

        apps = self.migrate(AFTER)
        Actor = apps.get_model("actor", "Actor")
        self.assertEqual(self.groups_of(Actor, actor.id), [])
        self.assertFalse(
            apps.get_model("classify", "IndigenousGroup").objects.exists())
