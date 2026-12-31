"""Tests de l'alerte e-mail. Aucun e-mail réel n'est envoyé.

Lancer, depuis la racine du projet : npm run test:python
"""

import os
import smtplib
import sqlite3
import sys
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "python"))

import notification  # noqa: E402
import web_server  # noqa: E402
from test_music_web import web_answers  # noqa: E402

SETTINGS = {"NOTIFY_GMAIL_ADDRESS": "lab@example.com",
            "NOTIFY_GMAIL_APP_PASSWORD": "app-password",
            "NOTIFY_TO": "owner@example.com"}


class Notification(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "test.db"

    def post(self, notify, answers=None):
        client = web_server.create_app(self.database, notify=notify).test_client()
        return client.post("/api/music/requests",
                           json={"answers": answers or web_answers()}).status_code

    def saved(self):
        with closing(sqlite3.connect(self.database)) as connection:
            return connection.execute("SELECT count(*) FROM requests").fetchone()[0]

    def post_through_gmail(self, smtp):
        with patch.dict(os.environ, SETTINGS), \
                patch.object(notification.smtplib, "SMTP_SSL", smtp):
            before = set(threading.enumerate())
            status = self.post(notification.create_notifier())
            for thread in set(threading.enumerate()) - before:
                thread.join(5)
        return status

    def test_message_contains_no_personal_data(self):
        with patch.object(notification.smtplib, "SMTP_SSL") as smtp:
            self.assertEqual(self.post_through_gmail(smtp), 201)
        gmail = smtp.return_value.__enter__.return_value
        gmail.login.assert_called_once_with("lab@example.com", "app-password")
        message = gmail.send_message.call_args.args[0]
        self.assertEqual(sorted(message.keys()), sorted([
            "From", "To", "Subject", "Content-Type", "Content-Transfer-Encoding",
            "MIME-Version"]))
        self.assertEqual(message["Subject"], "Meily Lab : nouvelle demande MUSIC")
        self.assertEqual(message["To"], "owner@example.com")
        self.assertEqual(message.get_content(),
                         "Une nouvelle demande MUSIC a été enregistrée.\n")

    def test_request_is_saved_when_gmail_fails(self):
        for error in (smtplib.SMTPAuthenticationError(535, b"lab@example.com refused"),
                      TimeoutError("private detail"), OSError("private detail")):
            with self.subTest(error=type(error).__name__), \
                    self.assertLogs("meily.notification", "ERROR") as logs, \
                    patch.object(notification.smtplib, "SMTP_SSL",
                                 side_effect=error) as smtp:
                before = self.saved() if self.database.exists() else 0
                self.assertEqual(self.post_through_gmail(smtp), 201)
                self.assertEqual(self.saved(), before + 1)
                self.assertNotIn("private detail", logs.output[0])
                self.assertNotIn("@", logs.output[0])

    def test_answer_does_not_wait_for_gmail(self):
        release = threading.Event()
        self.addCleanup(release.set)
        with patch.dict(os.environ, SETTINGS), \
                patch.object(notification, "send", lambda *values: release.wait(10)):
            self.assertEqual(self.post(notification.create_notifier()), 201)
            self.assertFalse(release.is_set())
        self.assertEqual(self.saved(), 1)

    def test_request_is_saved_when_notification_cannot_start(self):
        def broken():
            raise RuntimeError("can't start new thread")
        with self.assertLogs("web_server", "ERROR"):
            self.assertEqual(self.post(broken), 201)
        self.assertEqual(self.saved(), 1)

    def test_no_notification_without_a_saved_request(self):
        calls = []
        answers = web_answers()
        answers["contact"]["email"] = "invalid"
        self.assertEqual(self.post(lambda: calls.append(1), answers), 422)
        with patch.object(web_server.storage, "save_music_request",
                          side_effect=sqlite3.OperationalError("full")), \
                self.assertLogs("web_server", "ERROR"):
            self.assertEqual(self.post(lambda: calls.append(1)), 500)
        self.assertEqual(calls, [])

    def test_missing_setting_turns_notifications_off(self):
        for name in SETTINGS:
            with self.subTest(name=name), \
                    patch.dict(os.environ, {**SETTINGS, name: ""}), \
                    self.assertLogs("meily.notification", "WARNING"):
                self.assertIsNone(notification.create_notifier())


if __name__ == "__main__":
    unittest.main()
