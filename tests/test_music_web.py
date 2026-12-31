"""Tests du questionnaire web : validation côté serveur et API locale.

Lancer, depuis la racine du projet : python3 -m unittest discover -s tests -v

Le serveur de test utilise un port libre et une base temporaire : ni la base
principale ni la base de développement ne sont ouvertes.
"""

import copy
import http.client
import json
import sqlite3
import sys
import tempfile
import threading
import unittest
from contextlib import closing, redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "python"))

import music_storage as storage  # noqa: E402
import web_server  # noqa: E402
from music_validation import step_errors, validate  # noqa: E402


def web_answers():
    """Réponses brutes, telles que le navigateur les envoie."""
    return {
        "project": {"description": " Sports studio ",
                    "project_type": "Multiple tracks"},
        "music": {
            "volume_scope": "Volume per activity",
            "activities": [
                {"name": "Yoga", "musical_style": "Ambient",
                 "specific_requirements": "No",
                 "volume": {"type": "Number of tracks", "track_count": "10"}},
                {"name": "Boxing", "musical_style": "Electronic",
                 "specific_requirements": "Yes",
                 "requirements_details": "No vocals",
                 "volume": {"type": "Total duration", "duration_hours": "2",
                            "duration_minutes": ""}}]},
        "usage": {"uses": ["Events", "Digital content"],
                  "digital_platforms": ["Website"], "monetised": "Yes",
                  "event_type": "Public event", "event_frequency": "Recurring",
                  "licence_duration": "1 year", "exclusivity": "No",
                  "service_type": "Recurring deliveries",
                  "delivery_frequency": "Monthly"},
        "delivery": {"has_deadline": "Yes", "deadline": "Around March",
                     "amount": "1500,50", "currency": "EUR",
                     "budget_scope": "Per delivery"},
        "contact": {"full_name": "Test Studio", "email": "studio@example.com"},
    }


class ServerValidation(unittest.TestCase):

    def errors_after(self, change):
        answers = web_answers()
        change(answers)
        return validate(answers)[1]

    def assert_only_error(self, path, change):
        self.assertEqual(list(self.errors_after(change)), [path])

    def test_valid_answers(self):
        request, errors = validate(web_answers())
        self.assertEqual(errors, {})
        self.assertEqual(request["project"]["description"], "Sports studio")
        self.assertEqual(request["usage"]["uses"], ["Digital content", "Events"])
        self.assertEqual(request["music"]["activities"][1]["volume"]["duration"],
                         {"hours": 2, "minutes": 0})

    def test_required_and_conditional_answers(self):
        cases = {
            "project.description": lambda a: a["project"].update(description="  "),
            "music.activities.0.name": lambda a: a["music"]["activities"][0].pop("name"),
            "music.activities.1.requirements_details":
                lambda a: a["music"]["activities"][1].pop("requirements_details"),
            "music.volume_scope": lambda a: a["music"].pop("volume_scope"),
            "usage.uses": lambda a: a["usage"].update(uses=[]),
            "usage.custom_duration":
                lambda a: a["usage"].update(licence_duration="Custom duration"),
            "usage.frequency_details":
                lambda a: a["usage"].update(delivery_frequency="Other"),
            "usage.number_of_locations":
                lambda a: a["usage"]["uses"].append("Physical venues"),
            "delivery.deadline": lambda a: a["delivery"].pop("deadline"),
            "delivery.other_currency": lambda a: a["delivery"].update(currency="Other"),
            "delivery.budget_scope": lambda a: a["delivery"].pop("budget_scope"),
            "contact.email": lambda a: a["contact"].update(email="studio@"),
        }
        for path, change in cases.items():
            with self.subTest(path=path):
                self.assert_only_error(path, change)

    def test_invalid_numbers(self):
        def track_count(value):
            return lambda a: a["music"]["activities"][0]["volume"].update(
                track_count=value)
        for value in ("0", "1000", "", "ten", "1.5", None, 10, ["1"]):
            with self.subTest(value=value):
                self.assert_only_error("music.activities.0.volume.track_count",
                                       track_count(value))
        for amount in ("0", "-5", "abc", "1.234", "NaN", "1e999"):
            with self.subTest(amount=amount):
                self.assert_only_error(
                    "delivery.amount", lambda a: a["delivery"].update(amount=amount))

    def test_inapplicable_answers_are_excluded(self):
        answers = web_answers()
        answers["project"]["project_type"] = "Not sure yet"
        answers["usage"]["service_type"] = "One-time delivery"
        answers["usage"]["library_evolution"] = "Expand my existing library"
        answers["usage"]["uses"] = ["Personal use"]
        answers["delivery"]["has_deadline"] = "No, I'm flexible"
        request, errors = validate(answers)

        self.assertEqual(errors, {})
        self.assertEqual(set(request["music"]), {
            "musical_style", "musical_references", "specific_requirements"})
        for key in ("library_evolution", "delivery_frequency", "event_type",
                    "digital_platforms"):
            self.assertNotIn(key, request["usage"])
        self.assertNotIn("deadline", request["delivery"])
        self.assertNotIn("scope", request["delivery"]["budget"])

    def test_single_activity_uses_overall_volume(self):
        answers = web_answers()
        answers["music"]["activities"].pop()
        answers["music"]["overall_volume"] = {"type": "Not sure yet"}
        request, errors = validate(answers)
        self.assertEqual(errors, {})
        self.assertEqual(request["music"]["volume_scope"], "Overall volume")
        self.assertNotIn("volume", request["music"]["activities"][0])

    def test_malformed_answers_never_crash(self):
        for raw in (None, [], "text", {}, {"music": []}, {"usage": {"uses": "Events"}},
                    {"project": {"description": "\ud800", "project_type": {}}}):
            with self.subTest(raw=raw):
                request, errors = validate(raw)
                self.assertIsNone(request)
                self.assertTrue(errors)

    def test_errors_are_filtered_by_step(self):
        errors = {"project.description": "x", "contact.email": "y"}
        self.assertEqual(step_errors(errors, 5), {"contact.email": "y"})


class LocalApi(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.db"
        self.server = web_server.create_server(self.path, 0)
        thread = threading.Thread(target=self.server.serve_forever, args=(0.01,))
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(self.server.shutdown)
        logs = redirect_stderr(StringIO())
        logs.__enter__()
        self.addCleanup(logs.__exit__, None, None, None)

    def call(self, method, path, body=None, content_type="application/json"):
        with closing(http.client.HTTPConnection(
                "127.0.0.1", self.server.server_port, timeout=5)) as connection:
            data = None if body is None else json.dumps(body)
            connection.request(method, path, data, {"Content-Type": content_type})
            response = connection.getresponse()
            return response.status, json.loads(response.read())

    def count(self, table):
        with closing(sqlite3.connect(self.path)) as connection:
            return connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]

    def test_form_contains_texts_and_options(self):
        status, form = self.call("GET", "/api/music/form")
        self.assertEqual(status, 200)
        self.assertEqual(len(form["licensing_info"]), 5)
        self.assertIn("Multiple tracks", form["options"]["project_type"])

    def test_check_returns_summary_and_saves_nothing(self):
        status, result = self.call("POST", "/api/music/check",
                                   {"answers": web_answers()})
        self.assertEqual((status, result["errors"]), (200, {}))
        self.assertEqual(len(result["summary"]), 5)
        self.assertFalse(self.path.exists())

    def test_confirmed_request_is_saved_without_revealing_data(self):
        status, result = self.call("POST", "/api/music/requests",
                                   {"answers": web_answers()})
        self.assertEqual((status, result), (201, {"saved": True}))
        self.assertEqual(self.count("requests"), 1)
        self.assertEqual(self.count("music_activities"), 2)

        # Même e-mail : même réponse, un seul client, deux demandes.
        again = copy.deepcopy(web_answers())
        again["contact"]["email"] = " STUDIO@example.com "
        self.assertEqual(self.call("POST", "/api/music/requests", {"answers": again}),
                         (201, {"saved": True}))
        self.assertEqual((self.count("clients"), self.count("requests")), (1, 2))

    def test_invalid_request_is_refused_by_the_server(self):
        answers = web_answers()
        answers["contact"]["email"] = "invalid"
        status, result = self.call("POST", "/api/music/requests", {"answers": answers})
        self.assertEqual(status, 422)
        self.assertEqual(list(result["errors"]), ["contact.email"])
        self.assertFalse(self.path.exists())

    def test_no_route_reads_requests_or_files(self):
        for path in ("/", "/api/music/requests", "/api/music/clients",
                     "/database/meily-lab.db", "/../database/meily-lab.db"):
            with self.subTest(path=path):
                self.assertEqual(self.call("GET", path)[0], 404)

    def test_unexpected_requests_are_refused(self):
        self.assertEqual(self.call("POST", "/api/music/requests", {},
                                   content_type="text/plain")[0], 415)
        self.assertEqual(self.call("POST", "/api/music/requests", [])[0], 400)
        self.assertEqual(self.call("POST", "/api/music/check", {"step": 9})[0], 400)
        self.assertEqual(self.call("POST", "/api/music/requests",
                                   {"answers": "x" * 200_000})[0], 413)

    def test_database_error_details_stay_private(self):
        with patch.object(storage, "save_music_request",
                          side_effect=sqlite3.OperationalError("secret detail")):
            status, result = self.call("POST", "/api/music/requests",
                                       {"answers": web_answers()})
        self.assertEqual(status, 500)
        self.assertNotIn("secret", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
