"""Tests d'intégration : questionnaire MUSIC -> base SQLite.

Lancer, depuis la racine du projet : python3 -m unittest discover -s tests -v

Bases en mémoire ou fichiers temporaires uniquement : la base principale
(database/meily-lab.db) n'est jamais ouverte.
"""

import copy
import io
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "python"))

import brief_projet as brief  # noqa: E402
import music_storage as storage  # noqa: E402

TABLES = ["clients", "requests", "music_requests", "music_activities",
          "music_usages", "music_usage_channels"]


def single_track_request(**contact):
    """Demande la plus simple, au format produit par le questionnaire."""
    return {
        "project": {"description": "Short film", "project_type": "Single track"},
        "music": {"track_count": 1, "duration_preference": "Specific duration",
                  "duration": {"minutes": 3, "seconds": 42},
                  "musical_style": "Cinematic", "musical_references": None,
                  "specific_requirements": "No"},
        "usage": {"uses": ["Personal use"], "additional_usage_info": None,
                  "licence_duration": "One-time use", "exclusivity": "No",
                  "service_type": "One-time delivery"},
        "delivery": {"has_deadline": "No, I'm flexible", "budget": None},
        "contact": {"full_name": "Test Person", "email": "test@example.com",
                    "company": None, "additional_info": None, **contact},
    }


def library_request():
    """Demande la plus complète : deux activités, volumes et usages variés."""
    return {
        "project": {"description": "Sports studio",
                    "project_type": "Multiple tracks"},
        "music": {"volume_scope": "Volume per activity", "activities": [
            {"name": "Yoga", "musical_style": "Ambient",
             "musical_references": "Brian Eno", "specific_requirements": "Yes",
             "requirements_details": "No vocals",
             "volume": {"type": "Number of tracks", "track_count": 10}},
            {"name": "Boxing", "musical_style": "Electronic",
             "musical_references": None, "specific_requirements": "Not sure yet",
             "volume": {"type": "Total duration",
                        "duration": {"hours": 2, "minutes": 30}}}]},
        "usage": {"uses": ["Physical venues", "Digital content", "Advertising",
                           "Events"],
                  "number_of_locations": 3,
                  "digital_platforms": ["Social media", "Podcasts"],
                  "monetised": "No",
                  "advertising_channels": ["Social media", "Radio"],
                  "event_type": "Public event", "event_frequency": "Recurring",
                  "additional_usage_info": "Opening in spring",
                  "licence_duration": "Custom duration",
                  "custom_duration": "18 months", "exclusivity": "Yes",
                  "service_type": "Recurring deliveries",
                  "delivery_frequency": "Other",
                  "frequency_details": "Every 2 months",
                  "library_evolution": None},
        "delivery": {"has_deadline": "Yes", "deadline": "Around March",
                     "budget": {"amount": Decimal("1500.50"), "currency": "Other",
                                "other_currency": "CHF", "scope": "Per delivery"}},
        "contact": {"full_name": "Test Studio", "email": "studio@example.com",
                    "company": "Studio Test", "additional_info": "Call me"},
    }


def read(connection, table):
    """Lignes de la table, sans les colonnes NULL."""
    cursor = connection.execute(f"SELECT * FROM {table} ORDER BY rowid")
    names = [column[0] for column in cursor.description]
    return [{name: value for name, value in zip(names, row) if value is not None}
            for row in cursor]


class SaveRequest(unittest.TestCase):
    """Conversion des réponses et enregistrement dans les six tables."""

    def setUp(self):
        self.db = storage.open_database(":memory:")
        self.addCleanup(self.db.close)

    def save(self, request):
        return storage.save_music_request(self.db, request)

    def test_single_track(self):
        self.assertEqual(self.save(single_track_request()), 1)

        self.assertEqual(read(self.db, "clients"), [
            {"client_id": 1, "full_name": "Test Person", "email": "test@example.com"}])
        request, = read(self.db, "requests")
        self.assertTrue(request.pop("created_at"))
        self.assertEqual(request, {"request_id": 1, "client_id": 1,
                                   "category": "Music", "status": "New request",
                                   "is_read": 0})
        self.assertEqual(read(self.db, "music_requests"), [
            {"request_id": 1, "project_description": "Short film",
             "project_type": "Single track", "track_count": 1,
             "duration_seconds": 222, "duration_preference": "Specific duration",
             "licence_duration": "One-time use", "exclusivity": "No",
             "service_type": "One-time delivery"}])
        self.assertEqual(read(self.db, "music_activities"), [
            {"activity_id": 1, "request_id": 1, "musical_style": "Cinematic",
             "specific_requirements": "No"}])
        self.assertEqual(read(self.db, "music_usages"), [
            {"usage_id": 1, "request_id": 1, "usage_type": "Personal use"}])
        self.assertEqual(read(self.db, "music_usage_channels"), [])

    def test_complete_library(self):
        self.save(library_request())

        self.assertEqual(read(self.db, "music_requests"), [
            {"request_id": 1, "project_description": "Sports studio",
             "project_type": "Multiple tracks",
             "volume_scope": "Volume per activity",
             "licence_duration": "Custom duration",
             "licence_duration_details": "18 months", "exclusivity": "Yes",
             "service_type": "Recurring deliveries", "delivery_frequency": "Other",
             "delivery_frequency_details": "Every 2 months",
             "delivery_deadline": "Around March", "budget_amount": 1500.5,
             "budget_currency": "Other", "budget_currency_details": "CHF",
             "budget_scope": "Per delivery",
             "additional_usage_information": "Opening in spring",
             "additional_information": "Call me"}])
        self.assertEqual(read(self.db, "music_activities"), [
            {"activity_id": 1, "request_id": 1, "activity_name": "Yoga",
             "musical_style": "Ambient", "musical_references": "Brian Eno",
             "specific_requirements": "Yes", "requirements_details": "No vocals",
             "volume_type": "Number of tracks", "track_count": 10},
            {"activity_id": 2, "request_id": 1, "activity_name": "Boxing",
             "musical_style": "Electronic", "specific_requirements": "Not sure yet",
             "volume_type": "Total duration", "duration_seconds": 9000}])
        self.assertEqual(read(self.db, "music_usages"), [
            {"usage_id": 1, "request_id": 1, "usage_type": "Physical venues",
             "location_count": 3},
            {"usage_id": 2, "request_id": 1, "usage_type": "Digital content",
             "is_monetised": 0},
            {"usage_id": 3, "request_id": 1, "usage_type": "Advertising"},
            {"usage_id": 4, "request_id": 1, "usage_type": "Events",
             "event_type": "Public event", "event_frequency": "Recurring"}])
        self.assertCountEqual(read(self.db, "music_usage_channels"), [
            {"usage_id": 2, "channel": "Social media"},
            {"usage_id": 2, "channel": "Podcasts"},
            {"usage_id": 3, "channel": "Social media"},
            {"usage_id": 3, "channel": "Radio"}])

    def test_overall_volume_is_stored_on_the_project(self):
        request = library_request()
        request["music"]["volume_scope"] = "Overall volume"
        request["music"]["overall_volume"] = {"type": "Not sure yet"}
        for activity in request["music"]["activities"]:
            del activity["volume"]
        self.save(request)

        music, = read(self.db, "music_requests")
        self.assertEqual(music["volume_type"], "Not sure yet")
        self.assertNotIn("track_count", music)
        for activity in read(self.db, "music_activities"):
            self.assertNotIn("volume_type", activity)

    def test_undecided_project_has_no_volume(self):
        request = single_track_request()
        request["project"]["project_type"] = "Not sure yet"
        for key in ("track_count", "duration_preference", "duration"):
            del request["music"][key]
        self.save(request)

        music, = read(self.db, "music_requests")
        for column in ("volume_scope", "volume_type", "track_count",
                       "duration_seconds", "duration_preference"):
            self.assertNotIn(column, music)
        self.assertEqual(len(read(self.db, "music_activities")), 1)

    def test_same_email_reuses_client_without_changing_it(self):
        self.save(single_track_request())
        for email in ("test@example.com", "TEST@example.com", "  test@Example.com "):
            self.save(single_track_request(email=email, full_name="Other Name",
                                           company="New Company"))

        self.assertEqual(read(self.db, "clients"), [
            {"client_id": 1, "full_name": "Test Person", "email": "test@example.com"}])
        self.assertEqual([row["client_id"] for row in read(self.db, "requests")],
                         [1, 1, 1, 1])

    def test_different_email_creates_another_client(self):
        self.save(single_track_request())
        self.save(single_track_request(email="second@example.com"))
        self.assertEqual([row["client_id"] for row in read(self.db, "requests")],
                         [1, 2])

    def test_error_on_last_insert_cancels_everything(self):
        self.save(single_track_request())
        before = {table: read(self.db, table) for table in TABLES}
        request = library_request()
        request["usage"]["advertising_channels"] = ["Social media", "Invalid"]

        with self.assertRaises(sqlite3.IntegrityError):
            self.save(request)

        self.assertEqual({table: read(self.db, table) for table in TABLES}, before)
        self.assertFalse(self.db.in_transaction)

    def test_schema_accepts_every_option_of_the_questionnaire(self):
        """Une option ajoutée en Python mais refusée par la base est détectée."""
        fields = [
            ("project", "project_type", brief.PROJECT_TYPES),
            ("usage", "licence_duration", brief.LICENCE_DURATIONS),
            ("usage", "exclusivity", brief.EXCLUSIVITY_CHOICES),
            ("usage", "service_type", brief.SERVICE_TYPES),
            ("usage", "delivery_frequency", brief.DELIVERY_FREQUENCIES),
            ("usage", "library_evolution", brief.LIBRARY_EVOLUTIONS),
            ("usage", "event_type", brief.EVENT_TYPES),
            ("usage", "event_frequency", brief.EVENT_FREQUENCIES),
            ("usage", "digital_platforms", [[p] for p in brief.DIGITAL_PLATFORMS]),
            ("usage", "advertising_channels",
             [[c] for c in brief.ADVERTISING_CHANNELS]),
            ("music", "volume_scope", brief.VOLUME_SCOPES),
            ("music", "duration_preference", brief.DURATION_PREFERENCES),
            ("music", "overall_volume", [{"type": t} for t in brief.VOLUME_TYPES]),
        ]
        cases = []
        for step, field, options in fields:
            for option in options:
                request = copy.deepcopy(library_request())
                request[step][field] = option
                if field == "project_type":
                    request["music"]["track_count"] = 1
                cases.append((field, option, request))
        for option in brief.USES:
            request = library_request()
            request["usage"]["uses"] = [option]
            cases.append(("uses", option, request))
        for option in brief.YES_NO_UNSURE:
            request = library_request()
            request["music"]["activities"][0]["specific_requirements"] = option
            cases.append(("specific_requirements", option, request))
        for key, options in (("currency", brief.CURRENCIES),
                             ("scope", brief.BUDGET_SCOPES)):
            for option in options:
                request = library_request()
                request["delivery"]["budget"][key] = option
                cases.append((key, option, request))
        for field, option, request in cases:
            with self.subTest(field=field, option=option):
                self.save(request)


class QuestionnaireToDatabase(unittest.TestCase):
    """Parcours complet dans le terminal, avec des réponses simulées."""

    # Music, Start, projet, Single track, durée 3 min 42 s, style, références,
    # exigences, Personal use, précisions, licence, exclusivité, service,
    # échéance, budget, devise, nom, e-mail, organisation, informations.
    ANSWERS = ["1", "1", "Short film", "1", "1", "3", "42", "Cinematic", "", "2",
               "5", "", "1", "2", "1", "1", "Around March", "300", "", "Test Person",
               "test@example.com", "", ""]
    CONFIRM = "6"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.db"

    def run_main(self, answers):
        output = io.StringIO()
        with patch("builtins.input", side_effect=answers), redirect_stdout(output):
            brief.main(self.path)
        return output.getvalue()

    def read(self, table):
        with closing(sqlite3.connect(self.path)) as connection:
            return read(connection, table)

    def test_confirmed_request_is_saved(self):
        output = self.run_main(self.ANSWERS + [self.CONFIRM])

        self.assertIn("request no. 1 is saved", output)
        self.assertEqual(self.read("clients")[0]["full_name"], "Test Person")
        music, = self.read("music_requests")
        self.assertEqual(music["duration_seconds"], 222)
        self.assertEqual(music["delivery_deadline"], "Around March")
        self.assertEqual(music["budget_amount"], 300)
        self.assertEqual(music["budget_currency"], "EUR")

    def test_interruption_before_confirmation_saves_nothing(self):
        output = self.run_main(self.ANSWERS + [KeyboardInterrupt])

        self.assertIn("Nothing has been sent or saved", output)
        self.assertFalse(self.path.exists())

    def test_failed_save_keeps_answers_and_allows_retry(self):
        with patch.object(brief, "save_music_request",
                          self.fail_once(storage.save_music_request)):
            output = self.run_main(self.ANSWERS + [self.CONFIRM, self.CONFIRM])

        self.assertIn("could not be saved (database is locked)", output)
        self.assertIn("request no. 1 is saved", output)
        self.assertEqual(len(self.read("requests")), 1)

    @staticmethod
    def fail_once(real_save):
        calls = []

        def save(connection, request):
            calls.append(request)
            if len(calls) == 1:
                raise sqlite3.OperationalError("database is locked")
            return real_save(connection, request)
        return save

    def ask(self, function, answers, *args):
        output = io.StringIO()
        with patch("builtins.input", side_effect=answers), redirect_stdout(output):
            return function(*args), output.getvalue()

    def test_track_count_above_999_is_asked_again(self):
        volume, output = self.ask(brief.ask_volume, ["1", "1000", "999"])
        self.assertEqual(volume["track_count"], 999)
        self.assertIn("between 1 and 999", output)

    def test_no_deadline_is_stored_as_null(self):
        delivery, _ = self.ask(brief.ask_delivery, ["2", ""], "One-time delivery")
        self.assertNotIn("deadline", delivery)


if __name__ == "__main__":
    unittest.main()
