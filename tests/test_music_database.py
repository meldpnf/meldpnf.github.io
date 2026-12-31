"""Tests automatisés de la base MUSIC : cas TC-DB-01 à TC-DB-15,
plus la règle d'unicité de l'e-mail (décision du 31 décembre 2026).

Campagne : docs/qa/music-database-test-campaign.md
Lancer, depuis la racine du projet : python3 -m unittest discover -s tests -v

Chaque test crée sa propre base en mémoire à partir de schema.sql.
Aucun fichier .db du projet n'est ouvert.
"""

import unittest
import sqlite3
from pathlib import Path

SCHEMA = Path(__file__).resolve().parent.parent / "database" / "schema.sql"


class MusicDatabaseTestCase(unittest.TestCase):
    """Base commune : une base neuve par test et quelques raccourcis."""

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA.read_text(encoding="utf-8"))
        self.db.execute("PRAGMA foreign_keys = ON")

    def insert(self, table, **values):
        columns = ", ".join(values)
        marks = ", ".join("?" for _ in values)
        self.db.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})",
                        tuple(values.values()))

    def rows(self, table, order_by="rowid", **filters):
        where = " AND ".join(f"{column} = ?" for column in filters) or "1"
        query = f"SELECT * FROM {table} WHERE {where} ORDER BY {order_by}"
        return [dict(row) for row in self.db.execute(query, tuple(filters.values()))]

    def assert_row(self, row, **expected):
        """Vérifie les valeurs attendues. Toute autre colonne doit être NULL."""
        self.assertEqual({key: value for key, value in row.items()
                          if value is not None}, expected)

    def assert_rejected(self, error_name, action):
        """L'action doit être refusée par la contrainte prévue, pas par une autre."""
        with self.assertRaises(sqlite3.IntegrityError) as caught:
            action()
        self.assertEqual(caught.exception.sqlite_errorname, error_name)
        return str(caught.exception)

    def insert_client_and_request(self, number, **client):
        self.insert("clients", client_id=number, **client)
        self.insert("requests", request_id=number, client_id=number, category="Music")

    def assert_client_and_request(self, number, **client):
        self.assert_row(*self.rows("clients"), client_id=number, **client)
        request, = self.rows("requests")
        self.assertIsNotNone(request.pop("created_at"))
        self.assert_row(request, request_id=number, client_id=number,
                        category="Music", status="New request", is_read=0)


class PositiveScenarios(MusicDatabaseTestCase):
    """TC-DB-01 à 04 : des demandes réalistes sont enregistrées correctement."""

    def test_01_alice_several_activities_volume_per_activity(self):
        client = dict(full_name="Alice Martin", email="alice@example.com",
                      organization="Studio Horizon")
        music = dict(
            request_id=1, project_description="Music library for Studio Horizon",
            project_type="Multiple tracks", volume_scope="Volume per activity",
            licence_duration="1 year", exclusivity="No",
            service_type="Recurring deliveries", delivery_frequency="Monthly",
            library_evolution="Expand my existing library",
            delivery_deadline="Around March", budget_amount=300,
            budget_currency="EUR", budget_scope="Per delivery")
        pilates = dict(activity_id=1, request_id=1, activity_name="Pilates",
                       musical_style="Ambient", specific_requirements="No",
                       volume_type="Number of tracks", track_count=10)
        cardio = dict(activity_id=2, request_id=1, activity_name="Cardio",
                      musical_style="Electronic", specific_requirements="No",
                      volume_type="Total duration", duration_seconds=7200)
        venues = dict(usage_id=1, request_id=1, usage_type="Physical venues",
                      location_count=1)
        digital = dict(usage_id=2, request_id=1, usage_type="Digital content",
                       is_monetised=1)

        self.insert_client_and_request(1, **client)
        self.insert("music_requests", **music)
        self.insert("music_activities", **pilates)
        self.insert("music_activities", **cardio)
        self.insert("music_usages", **venues)
        self.insert("music_usages", **digital)
        self.insert("music_usage_channels", usage_id=2, channel="Social media")
        self.insert("music_usage_channels", usage_id=2, channel="Website")

        self.assert_client_and_request(1, **client)
        self.assert_row(*self.rows("music_requests"), **music)
        activities = self.rows("music_activities", request_id=1)
        self.assertEqual(len(activities), 2)
        self.assert_row(activities[0], **pilates)
        self.assert_row(activities[1], **cardio)
        usages = self.rows("music_usages", request_id=1)
        self.assertEqual(len(usages), 2)
        self.assert_row(usages[0], **venues)
        self.assert_row(usages[1], **digital)
        self.assertEqual(self.rows("music_usage_channels", order_by="channel"), [
            {"usage_id": 2, "channel": "Social media"},
            {"usage_id": 2, "channel": "Website"}])

    def test_02_paul_single_track_personal_use(self):
        client = dict(full_name="Paul Dupont", email="paul@example.com")
        music = dict(
            request_id=2, project_description="Personal music project",
            project_type="Single track", track_count=1, duration_seconds=222,
            duration_preference="Specific duration",
            licence_duration="One-time use", exclusivity="No",
            service_type="One-time delivery")
        activity = dict(activity_id=1, request_id=2, musical_style="Cinematic",
                        specific_requirements="No")
        usage = dict(usage_id=1, request_id=2, usage_type="Personal use")

        self.insert_client_and_request(2, **client)
        self.insert("music_requests", **music)
        self.insert("music_activities", **activity)
        self.insert("music_usages", **usage)

        self.assert_client_and_request(2, **client)
        self.assert_row(*self.rows("music_requests"), **music)
        self.assert_row(*self.rows("music_activities"), **activity)
        self.assert_row(*self.rows("music_usages"), **usage)
        self.assertEqual(self.rows("music_usage_channels"), [])

    def test_03_clara_undecided_project_custom_licence(self):
        client = dict(full_name="Clara Bernard", email="clara@example.com",
                      organization="Studio Nova")
        music = dict(
            request_id=3, project_description="Music for Studio Nova",
            project_type="Not sure yet", licence_duration="Custom duration",
            licence_duration_details="18 months", exclusivity="To be discussed",
            service_type="To be discussed")
        activity = dict(activity_id=1, request_id=3,
                        musical_style="Atmospheric electronic",
                        specific_requirements="Yes",
                        requirements_details="Instrumental only")
        advertising = dict(usage_id=4, request_id=3, usage_type="Advertising")
        events = dict(usage_id=5, request_id=3, usage_type="Events",
                      event_type="Corporate event", event_frequency="One-time")

        self.insert_client_and_request(3, **client)
        self.insert("music_requests", **music)
        self.insert("music_activities", **activity)
        self.insert("music_usages", **advertising)
        self.insert("music_usages", **events)
        self.insert("music_usage_channels", usage_id=4, channel="Online advertising")

        self.assert_client_and_request(3, **client)
        self.assert_row(*self.rows("music_requests"), **music)
        self.assert_row(*self.rows("music_activities"), **activity)
        usages = self.rows("music_usages", request_id=3)
        self.assertEqual(len(usages), 2)
        self.assert_row(usages[0], **advertising)
        self.assert_row(usages[1], **events)
        self.assertEqual(self.rows("music_usage_channels"),
                         [{"usage_id": 4, "channel": "Online advertising"}])

    def test_04_david_overall_volume_recurring_deliveries(self):
        client = dict(full_name="David Moreau", email="david@example.com",
                      organization="Studio Atlas")
        music = dict(
            request_id=4, project_description="Music library for Studio Atlas",
            project_type="Multiple tracks", volume_scope="Overall volume",
            volume_type="Total duration", duration_seconds=10800,
            licence_duration="6 months", exclusivity="Yes",
            service_type="Recurring deliveries",
            delivery_frequency="Every 3 months",
            library_evolution="Replace my entire library", budget_amount=450,
            budget_currency="EUR", budget_scope="Whole project")
        relaxation = dict(activity_id=1, request_id=4, activity_name="Relaxation",
                          musical_style="Ambient", specific_requirements="No")
        meditation = dict(activity_id=2, request_id=4, activity_name="Meditation",
                          musical_style="Acoustic",
                          specific_requirements="Not sure yet")
        usage = dict(usage_id=6, request_id=4, usage_type="Digital content",
                     is_monetised=0)

        self.insert_client_and_request(4, **client)
        self.insert("music_requests", **music)
        self.insert("music_activities", **relaxation)
        self.insert("music_activities", **meditation)
        self.insert("music_usages", **usage)
        self.insert("music_usage_channels", usage_id=6, channel="Podcasts")

        self.assert_client_and_request(4, **client)
        self.assert_row(*self.rows("music_requests"), **music)
        activities = self.rows("music_activities", request_id=4)
        self.assertEqual(len(activities), 2)
        self.assert_row(activities[0], **relaxation)
        self.assert_row(activities[1], **meditation)
        self.assert_row(*self.rows("music_usages"), **usage)
        self.assertEqual(self.rows("music_usage_channels"),
                         [{"usage_id": 6, "channel": "Podcasts"}])


class IntegrityConstraints(MusicDatabaseTestCase):
    """TC-DB-05 à 15 : la base refuse les données invalides."""

    def setUp(self):
        super().setUp()
        # Le minimum nécessaire : Alice, sa demande, Pilates et un usage.
        self.insert_client_and_request(1, full_name="Alice Martin",
                                       email="alice@example.com")
        self.insert("music_requests", request_id=1,
                    project_description="Music library for Studio Horizon",
                    project_type="Multiple tracks", licence_duration="1 year",
                    exclusivity="No", service_type="One-time delivery")
        self.insert("music_activities", activity_id=1, request_id=1,
                    activity_name="Pilates", musical_style="Ambient",
                    specific_requirements="No", volume_type="Number of tracks",
                    track_count=10)
        self.insert("music_usages", request_id=1, usage_type="Digital content")

    def set_track_count(self, value):
        self.db.execute("UPDATE music_activities SET track_count = ? "
                        "WHERE activity_id = 1", (value,))

    def assert_track_count_accepted(self, value):
        self.set_track_count(value)
        self.assertEqual(self.rows("music_activities")[0]["track_count"], value)

    def assert_track_count_rejected(self, value):
        message = self.assert_rejected("SQLITE_CONSTRAINT_CHECK",
                                       lambda: self.set_track_count(value))
        self.assertIn("track_count", message)
        self.assertEqual(self.rows("music_activities")[0]["track_count"], 10)

    def test_05_not_null_client_without_name(self):
        message = self.assert_rejected(
            "SQLITE_CONSTRAINT_NOTNULL",
            lambda: self.insert("clients", client_id=999, email="test@example.com"))
        self.assertIn("clients.full_name", message)
        self.assertEqual(self.rows("clients", client_id=999), [])

    def test_06_check_invalid_category(self):
        message = self.assert_rejected(
            "SQLITE_CONSTRAINT_CHECK",
            lambda: self.insert("requests", request_id=999, client_id=1,
                                category="Photography"))
        self.assertIn("category", message)
        self.assertEqual(self.rows("requests", request_id=999), [])

    def test_07_track_count_0_rejected(self):
        self.assert_track_count_rejected(0)

    def test_08_track_count_1_accepted(self):
        self.assert_track_count_accepted(1)

    def test_09_track_count_2_accepted(self):
        self.assert_track_count_accepted(2)

    def test_10_track_count_998_accepted(self):
        self.assert_track_count_accepted(998)

    def test_11_track_count_999_accepted(self):
        self.assert_track_count_accepted(999)

    def test_12_track_count_1000_rejected(self):
        self.assert_track_count_rejected(1000)

    def test_13_unique_duplicate_usage(self):
        self.assert_rejected(
            "SQLITE_CONSTRAINT_UNIQUE",
            lambda: self.insert("music_usages", request_id=1,
                                usage_type="Digital content"))
        self.assertEqual(len(self.rows("music_usages", request_id=1)), 1)

    def test_14_primary_key_duplicate_client(self):
        self.assert_rejected(
            "SQLITE_CONSTRAINT_PRIMARYKEY",
            lambda: self.insert("clients", client_id=1, full_name="Thomas Martin",
                                email="thomas@example.com"))
        self.assertEqual([row["full_name"] for row in self.rows("clients")],
                         ["Alice Martin"])

    def test_15_foreign_key_missing_client(self):
        self.assert_rejected(
            "SQLITE_CONSTRAINT_FOREIGNKEY",
            lambda: self.insert("requests", request_id=1001, client_id=999,
                                category="Music"))
        self.assertEqual(self.rows("requests", request_id=1001), [])

    def test_16_unique_client_email(self):
        """Test automatisé uniquement : ne fait pas partie de la campagne manuelle."""
        for email in ("alice@example.com", "ALICE@Example.com", " alice@example.com "):
            with self.subTest(email=email):
                message = self.assert_rejected(
                    "SQLITE_CONSTRAINT_UNIQUE",
                    lambda: self.insert("clients", full_name="Other", email=email))
                self.assertIn("clients_email_unique", message)
        self.assertEqual(len(self.rows("clients")), 1)


if __name__ == "__main__":
    unittest.main()
