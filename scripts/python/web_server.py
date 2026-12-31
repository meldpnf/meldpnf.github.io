"""Meily Lab — petit serveur local du questionnaire MUSIC.

Lancer depuis la racine du projet : npm run api
Vite (npm run dev) lui transmet les adresses qui commencent par /api.

Le serveur sait donner les options, vérifier des réponses et enregistrer une
demande. Aucune adresse ne permet de lire les clients ou les demandes.
Il n'est accessible que depuis cet ordinateur (127.0.0.1) et utilise par
défaut une base de développement, jamais la base principale.
"""

import argparse
import json
import sys
import traceback
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import brief_projet as brief
import music_storage as storage
import music_validation as validation

DEVELOPMENT_DATABASE = storage.DATABASE_FOLDER / "meily-lab-dev.db"
MAX_BODY_BYTES = 100_000


def form_content():
    """Textes et options du questionnaire, partagés avec la version terminal."""
    return {
        "introduction": brief.INTRODUCTION,
        "licensing_info": [{"title": title, "text": text}
                           for title, text in brief.LICENSING_INFO.items()],
        "exclusivity_help": brief.EXCLUSIVITY_HELP,
        "step_titles": brief.STEP_TITLES,
        "default_currency": brief.DEFAULT_CURRENCY,
        "options": {
            "project_type": brief.PROJECT_TYPES,
            "duration_preference": brief.DURATION_PREFERENCES,
            "specific_requirements": brief.YES_NO_UNSURE,
            "volume_scope": brief.VOLUME_SCOPES,
            "volume_type": brief.VOLUME_TYPES,
            "uses": brief.USES,
            "digital_platforms": brief.DIGITAL_PLATFORMS,
            "monetised": brief.YES_NO,
            "advertising_channels": brief.ADVERTISING_CHANNELS,
            "event_type": brief.EVENT_TYPES,
            "event_frequency": brief.EVENT_FREQUENCIES,
            "licence_duration": brief.LICENCE_DURATIONS,
            "exclusivity": brief.EXCLUSIVITY_CHOICES,
            "service_type": brief.SERVICE_TYPES,
            "delivery_frequency": brief.DELIVERY_FREQUENCIES,
            "library_evolution": brief.LIBRARY_EVOLUTIONS,
            "has_deadline": brief.DEADLINE_CHOICES,
            "currency": brief.CURRENCIES,
            "budget_scope": brief.BUDGET_SCOPES,
        },
    }


class RequestError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def do_GET(self):
        if self.path == "/api/music/form":
            self.reply(200, form_content())
        else:
            self.reply(404, {"message": "Not found."})

    def do_POST(self):
        routes = {"/api/music/check": self.check, "/api/music/requests": self.save}
        action = routes.get(self.path)
        if action is None:
            self.reply(404, {"message": "Not found."})
            return
        try:
            status, content = action(self.read_json())
        except RequestError as error:
            status, content = error.status, {"message": str(error)}
        except Exception:  # Détail dans le terminal seulement, jamais au navigateur.
            traceback.print_exc(file=sys.stderr)
            status, content = 500, {"message": "Something went wrong."}
        self.reply(status, content)

    def check(self, body):
        """Vérifie une étape, ou tout le questionnaire avec le récapitulatif."""
        request, errors = validation.validate(body.get("answers"))
        step = body.get("step")
        if step is not None:
            if type(step) is not int or not 1 <= step <= len(validation.STEP_KEYS):
                raise RequestError(400, "Unknown step.")
            return 200, {"errors": validation.step_errors(errors, step)}
        summary = None
        if request:
            summary = [{"title": title, "lines": lines}
                       for title, lines in brief.summary_sections(request)]
        return 200, {"errors": errors, "summary": summary}

    def save(self, body):
        """Tout est revérifié ici : le navigateur n'est jamais cru sur parole."""
        request, errors = validation.validate(body.get("answers"))
        if errors:
            return 422, {"errors": errors}
        with closing(storage.open_database(self.server.database_path)) as connection:
            storage.save_music_request(connection, request)
        return 201, {"saved": True}

    def read_json(self):
        # Exiger du JSON empêche un autre site d'envoyer un formulaire ici.
        if self.headers.get_content_type() != "application/json":
            raise RequestError(415, "JSON expected.")
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise RequestError(411, "Content-Length required.")
        if not 0 <= length <= MAX_BODY_BYTES:
            raise RequestError(413, "Your answers are too long.")
        try:
            body = json.loads(self.rfile.read(length))
        except (ValueError, RecursionError):
            raise RequestError(400, "Invalid JSON.")
        if not isinstance(body, dict):
            raise RequestError(400, "Invalid JSON.")
        return body

    def reply(self, status, content):
        data = json.dumps(content).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


def create_server(database_path, port):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.database_path = Path(database_path)
    return server


def main():
    parser = argparse.ArgumentParser(description="Meily Lab local API")
    parser.add_argument("--database", type=Path, default=DEVELOPMENT_DATABASE)
    parser.add_argument("--port", type=int, default=8000)
    options = parser.parse_args()
    # Crée la base de développement au premier lancement, ou la met à jour.
    storage.open_database(options.database).close()
    server = create_server(options.database, options.port)
    print(f"API ready on http://127.0.0.1:{options.port} (Ctrl+C to stop)")
    print(f"Database: {options.database}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
