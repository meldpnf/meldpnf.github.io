"""Tests de la consultation des demandes. Aucune connexion à Render.

Lancer, depuis la racine du projet : npm run test:python
"""

import shlex
import sqlite3
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "python"))

import download_requests as download  # noqa: E402
import music_storage as storage  # noqa: E402
from test_music_storage import library_request, single_track_request  # noqa: E402


class DownloadRequests(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "production.db"
        with closing(storage.open_database(self.source)) as connection:
            storage.save_music_request(connection, single_track_request())
            storage.save_music_request(connection, library_request())

    def remote_copy(self):
        """Lance la vraie commande distante, sur la base temporaire."""
        command = download.REMOTE_COMMAND.replace(
            "/opt/render/project/src/.venv/bin/python", shlex.quote(sys.executable)
        ).replace("/var/data/meily-lab.db", str(self.source))
        return subprocess.run(["sh", "-c", command], stdout=subprocess.PIPE,
                              check=True).stdout

    def test_copy_is_complete_private_and_read_only(self):
        original = self.source.read_bytes()
        path, count = download.save_copy(self.remote_copy(), self.root / "private")
        self.assertEqual(count, 2)
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.source.read_bytes(), original)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o400)
        self.assertEqual(stat.S_IMODE(path.parent.stat().st_mode), 0o700)

    def test_unusable_copy_is_not_saved(self):
        data = self.remote_copy()
        for wrong in (b"", b"Permission denied", data[:5000]):
            with self.subTest(size=len(wrong)), self.assertRaises(SystemExit):
                download.save_copy(wrong, self.root / "private")
        self.assertFalse((self.root / "private").exists())

    def test_copies_stay_outside_the_project(self):
        self.assertFalse(download.PRIVATE_FOLDER.is_relative_to(ROOT))

    def test_only_a_render_address_is_accepted(self):
        env = self.root / ".env"
        env.write_text("RENDER_SSH_ADDRESS=srv-abc123@ssh.frankfurt.render.com\n")
        self.assertEqual(download.read_address(env), "srv-abc123@ssh.frankfurt.render.com")
        for value in ("", "-oProxyCommand=x", "srv-a@example.com",
                      "srv-a@ssh.frankfurt.render.com.example.com"):
            env.write_text(f"RENDER_SSH_ADDRESS={value}\n")
            with self.subTest(value=value), self.assertRaises(SystemExit):
                download.read_address(env)

    def test_queries_show_every_answer(self):
        sql = (ROOT / "database" / "read_requests.sql").read_text(encoding="utf-8")
        with closing(sqlite3.connect(self.source)) as connection:
            connection.execute("PRAGMA query_only = ON")
            results = []
            for query in sql.split(";")[:3]:
                cursor = connection.execute(query)
                names = [column[0] for column in cursor.description]
                results.append([dict(zip(names, row)) for row in cursor])
            expected = {row[0] for table in ("clients", "requests", "music_requests",
                                             "music_activities", "music_usages")
                        for row in connection.execute(
                            "SELECT name FROM pragma_table_info(?)", (table,))}
        requests, activities, usages = results
        shown = {name for result in results for name in result[0]}
        self.assertEqual(shown, expected | {"channels"})
        self.assertEqual((len(requests), len(activities), len(usages)), (2, 3, 5))
        self.assertEqual((requests[0]["email"], requests[0]["budget_amount"]),
                         ("studio@example.com", 1500.5))
        digital = next(row for row in usages if row["usage_type"] == "Digital content")
        self.assertEqual(set(digital["channels"].split(", ")), {"Social media", "Podcasts"})


if __name__ == "__main__":
    unittest.main()
