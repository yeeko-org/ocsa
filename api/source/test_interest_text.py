"""El texto de interés de la IA tras retirar `Interest`.

Dos cosas: la reescritura única de `Note.pre_mentions` (migración source
0041), que deja el texto del primer interés en `interest_text`, y el par
exigente/tolerante del campo: el esquema que se manda a la IA lo exige,
pero una precaptura guardada sin él se sigue leyendo.
"""
import copy
import datetime
import importlib
from unittest import mock

from django.test import SimpleTestCase, TestCase

from source.criteria.pre_capture import PreCaptureManager
from source.models import Article, ScrapedRecord, Source
from work_flux.test_helpers import make_status

migration = importlib.import_module(
    "source.migrations.0041_pre_mentions_interest_text")


class PreMentionsRewriteTests(SimpleTestCase):

    def test_first_interest_becomes_interest_text(self) -> None:
        participant = {"participant_group": 1, "interests": [
            {"text": "Defender el agua"}, {"text": "Segundo interés"}]}
        self.assertTrue(migration.flatten_participant(participant))
        self.assertEqual(participant["interest_text"], "Defender el agua")
        self.assertNotIn("interests", participant)

    def test_new_shape_is_left_alone(self) -> None:
        participant = {"participant_group": 1, "interest_text": "Ya está"}
        before = copy.deepcopy(participant)
        self.assertFalse(migration.flatten_participant(participant))
        self.assertEqual(participant, before)

    def test_empty_interests_gives_empty_text(self) -> None:
        participant = {"interests": []}
        self.assertTrue(migration.flatten_participant(participant))
        self.assertEqual(participant, {"interest_text": ""})

    def test_mention_without_participants_is_left_alone(self) -> None:
        pre_mentions = [{"project_full": {"name": "Presa"},
                         "actors": [{"uid": 1, "name": "Ejido"}]}]
        before = copy.deepcopy(pre_mentions)
        self.assertEqual(migration.flatten_pre_mentions(pre_mentions), 0)
        self.assertEqual(pre_mentions, before)

    def test_second_run_changes_nothing(self) -> None:
        pre_mentions = [
            {"participants": [
                {"interests": [{"text": "Frenar la mina"}]},
                {"interests": []},
                {"interest_text": "Nuevo"},
            ]},
            {"project_full": {}},
        ]
        self.assertEqual(migration.flatten_pre_mentions(pre_mentions), 2)
        after_first = copy.deepcopy(pre_mentions)
        self.assertEqual(migration.flatten_pre_mentions(pre_mentions), 0)
        self.assertEqual(pre_mentions, after_first)


def raw_mention(actor_extra: dict) -> dict:
    """Una mención cruda como la devuelve la IA, con un solo actor."""
    actor = {"uid": 1, "name": "Ejido La Esperanza",
             "sector_text": "Comunidad", "position_str": "oppose"}
    actor.update(actor_extra)
    return {
        "project_full": {"index": 1, "name": "Presa El Zapotillo",
                         "project_type_text": "Presa",
                         "parent_project_text": None},
        "actors": [actor],
    }


class InterestTextSchemaTests(TestCase):

    def test_ai_schema_requires_interest_text(self) -> None:
        schema_class = PreCaptureManager().get_schema_class(5)
        actor = schema_class.model_json_schema()["$defs"]["ActorFinal"]
        self.assertIn("interest_text", actor["required"])

    def test_stored_precapture_without_interest_text_rehydrates(self) -> None:
        make_status("pre_captured", "register")
        reforma = Source.objects.create(
            name="Reforma", main_url="https://www.reforma.com")
        day = datetime.date(2025, 8, 10)
        record = ScrapedRecord.objects.create(
            source=reforma, from_date=day, to_date=day, data={})
        cases = {"sin": ({}, ""),
                 "con": ({"interest_text": "Frenar la presa"},
                         "Frenar la presa")}
        for uid, (actor_extra, expected) in cases.items():
            with self.subTest(uid):
                article = Article.objects.create(
                    uid=uid, title="Nota", source=reforma, scraped=record,
                    url=f"https://example.test/{uid}", published_date=day,
                    pre_capture=[raw_mention(actor_extra)])
                with mock.patch("source.attachment.generate_attachment"):
                    PreCaptureManager().save_criteria_results(
                        None, None, article)
                article.refresh_from_db()
                participant = article.note.pre_mentions[0]["participants"][0]
                self.assertEqual(participant["interest_text"], expected)
