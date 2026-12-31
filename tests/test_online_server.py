"""Tests du serveur en ligne : pages du site, sécurité, limites et disque.

Lancer, depuis la racine du projet : npm run test:python

Site factice et base temporaire uniquement : aucune vraie base n'est ouverte.
"""

import os
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "python"))

import web_server  # noqa: E402
from test_music_web import web_answers  # noqa: E402


class OnlineServer(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.site = self.root / "dist"
        for path, text in {"index.html": "HOME", "music/index.html": "MUSIC",
                           "assets/app-123.js": "SCRIPT"}.items():
            file = self.site / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text)
        (self.root / "secret.txt").write_text("SECRET")
        self.database = self.root / "online.db"
        self.client = self.new_client()

    def new_client(self):
        app = web_server.create_app(self.database, self.site, online=True)
        return app.test_client()

    def get(self, path):
        response = self.client.get(path)
        self.addCleanup(response.close)
        return response

    def save(self, address="203.0.113.1"):
        return self.client.post("/api/music/requests", json={"answers": web_answers()},
                                headers={"X-Forwarded-For": address}).status_code

    def test_site_pages(self):
        self.assertEqual(self.get("/").text, "HOME")
        self.assertEqual(self.get("/music/").text, "MUSIC")
        self.assertIn("max-age=31536000",
                      self.get("/assets/app-123.js").headers["Cache-Control"])
        response = self.get("/music?from=contact")
        self.assertEqual((response.status_code, response.location),
                         (301, "/music/?from=contact"))

    def test_files_outside_the_site_are_never_served(self):
        for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/music/../../secret.txt",
                     "/..%2fsecret.txt", "/online.db",
                     "/scripts/python/web_server.py", "/.env", "/assets/"):
            with self.subTest(path=path):
                response = self.client.get(path, follow_redirects=True)
                self.addCleanup(response.close)
                self.assertEqual(response.status_code, 404)
                self.assertNotIn("SECRET", response.text)

    def test_security_headers(self):
        for path in ("/", "/api/music/form", "/missing"):
            with self.subTest(path=path):
                headers = self.get(path).headers
                self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
                self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertEqual(self.get("/api/music/form").headers["Cache-Control"], "no-store")

    def test_health(self):
        self.assertEqual(self.get("/api/health").get_json(), {"status": "ok"})

    def test_saves_are_limited_per_visitor(self):
        maximum = web_server.SAVES_PER_VISITOR[0]
        self.assertEqual([self.save() for _ in range(maximum + 1)], [201] * maximum + [429])
        self.assertEqual(self.save("203.0.113.2"), 201)
        with closing(sqlite3.connect(self.database)) as connection:
            count = connection.execute("SELECT count(*) FROM requests").fetchone()[0]
        self.assertEqual(count, maximum + 1)

    def test_total_limit_resists_false_addresses(self):
        with patch.object(web_server, "SAVES_IN_TOTAL", (3, 3600)):
            self.client = self.new_client()
        self.assertEqual([self.save(f"203.0.113.{n}") for n in range(4)],
                         [201, 201, 201, 429])

    def test_limit_restarts_after_the_period(self):
        limit = web_server.RateLimit((1, 60))
        with patch.object(web_server.time, "monotonic", return_value=1000) as clock:
            limit.hit("visitor")
            with self.assertRaises(web_server.RequestError):
                limit.hit("visitor")
            clock.return_value = 1060
            limit.hit("visitor")

    def test_requests_survive_a_restart(self):
        with patch.object(web_server, "SITE_FOLDER", self.site), \
                patch.dict(os.environ, {"MEILY_DATABASE": str(self.database)}):
            self.client = web_server.create_online_app().test_client()
            self.assertEqual(self.save(), 201)
            web_server.create_online_app()
        with closing(sqlite3.connect(self.database)) as connection:
            count = connection.execute("SELECT count(*) FROM requests").fetchone()[0]
        self.assertEqual(count, 1)

    def test_server_refuses_to_start_without_persistent_storage(self):
        with patch.object(web_server, "SITE_FOLDER", self.site):
            with patch.dict(os.environ), self.assertRaises(RuntimeError):
                os.environ.pop("MEILY_DATABASE", None)
                web_server.create_online_app()
            missing = str(self.root / "no-disk" / "online.db")
            with patch.dict(os.environ, {"MEILY_DATABASE": missing}), \
                    self.assertRaises(sqlite3.OperationalError):
                web_server.create_online_app()


if __name__ == "__main__":
    unittest.main()
