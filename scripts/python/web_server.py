"""Meily Lab — serveur du questionnaire MUSIC (Flask).

En local, depuis la racine du projet : npm run api
Vite (npm run dev) lui transmet les adresses qui commencent par /api. Il n'est
accessible que depuis cet ordinateur (127.0.0.1) et utilise par défaut une base
de développement, jamais la base principale.

En ligne (Render), Gunicorn lance create_online_app() : le même serveur donne
aussi les pages du site construites par Vite (dossier dist).
Voir docs/deployment-render.md.

Aucune adresse ne permet de lire les clients ou les demandes.
"""

import argparse
import json
import os
import threading
import time
from contextlib import closing
from pathlib import Path

from flask import Flask, current_app, jsonify, redirect, request, send_from_directory
from werkzeug.exceptions import HTTPException
from werkzeug.security import safe_join
from werkzeug.serving import make_server

import brief_projet as brief
import music_storage as storage
import music_validation as validation
import notification

DEVELOPMENT_DATABASE = storage.DATABASE_FOLDER / "meily-lab-dev.db"
SITE_FOLDER = Path(__file__).resolve().parents[2] / "dist"
MAX_BODY_BYTES = 100_000

# Limites contre les envois abusifs, en ligne seulement : (nombre, secondes).
CHECKS_PER_VISITOR = (120, 60)
SAVES_PER_VISITOR = (10, 3600)
# Toutes personnes confondues : tient même si quelqu'un falsifie son adresse IP.
SAVES_IN_TOTAL = (60, 3600)

ERROR_MESSAGES = {404: "Not found.", 405: "Method not allowed.",
                  413: "Your answers are too long."}

SECURITY_HEADERS = {
    # Le navigateur respecte le type annoncé pour chaque fichier.
    "X-Content-Type-Options": "nosniff",
    # Aucun autre site ne peut afficher Meily Lab dans un cadre (clickjacking).
    "Content-Security-Policy":
        "frame-ancestors 'none'; object-src 'none'; base-uri 'self'",
}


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


class RateLimit:
    """Compte les envois par visiteur, puis repart de zéro à chaque période.

    Les compteurs sont en mémoire : Gunicorn doit garder un seul processus.
    """
    MAX_VISITORS = 10_000  # Empêche de remplir la mémoire avec de fausses adresses.

    def __init__(self, limit):
        self.maximum, self.period = limit
        self.counts = {}
        self.period_end = 0
        self.lock = threading.Lock()

    def hit(self, visitor):
        with self.lock:
            now = time.monotonic()
            if now >= self.period_end:
                self.counts.clear()
                self.period_end = now + self.period
            count = self.counts.get(visitor, 0)
            full = count == 0 and len(self.counts) >= self.MAX_VISITORS
            if full or count >= self.maximum:
                raise RequestError(429, "Too many requests. Please try again later.")
            self.counts[visitor] = count + 1


def visitor_address():
    """Adresse du visiteur, transmise par Render dans X-Forwarded-For.

    Elle peut être falsifiée : elle sert seulement à limiter les envois.
    """
    forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    return (forwarded or request.remote_addr or "")[:64]


def create_app(database_path, site_folder=None, online=False, notify=None):
    """Prépare le serveur. Sans site_folder, seules les adresses /api existent.

    notify : fonction appelée après chaque demande enregistrée (alerte e-mail).
    """
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = MAX_BODY_BYTES
    check_limit = RateLimit(CHECKS_PER_VISITOR)
    save_limit = RateLimit(SAVES_PER_VISITOR)
    total_limit = RateLimit(SAVES_IN_TOTAL)

    @app.get("/api/health")
    def health():
        """Render vérifie ici que le serveur et la base répondent."""
        with closing(storage.open_database(database_path)) as connection:
            connection.execute("SELECT 1 FROM requests LIMIT 1")
        return {"status": "ok"}

    @app.get("/api/music/form")
    def form():
        return form_content()

    @app.post("/api/music/check")
    def check():
        """Vérifie une étape, ou tout le questionnaire avec le récapitulatif."""
        if online:
            check_limit.hit(visitor_address())
        body = read_json()
        music_request, errors = validation.validate(body.get("answers"))
        step = body.get("step")
        if step is not None:
            if type(step) is not int or not 1 <= step <= len(validation.STEP_KEYS):
                raise RequestError(400, "Unknown step.")
            return {"errors": validation.step_errors(errors, step)}
        summary = None
        if music_request:
            summary = [{"title": title, "lines": lines}
                       for title, lines in brief.summary_sections(music_request)]
        return {"errors": errors, "summary": summary}

    @app.post("/api/music/requests")
    def save():
        """Tout est revérifié ici : le navigateur n'est jamais cru sur parole."""
        body = read_json()
        music_request, errors = validation.validate(body.get("answers"))
        if errors:
            return {"errors": errors}, 422
        if online:
            save_limit.hit(visitor_address())
            total_limit.hit("all")
        with closing(storage.open_database(database_path)) as connection:
            storage.save_music_request(connection, music_request)
        if notify:
            try:
                notify()
            except Exception:  # La demande est enregistrée : l'alerte est secondaire.
                current_app.logger.error("Notification could not start.")
        return {"saved": True}, 201

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def site(path):
        return site_page(site_folder, path)

    app.register_error_handler(Exception, error_reply)
    app.after_request(add_headers)
    return app


def read_json():
    # Exiger du JSON empêche un autre site d'envoyer un formulaire ici.
    if request.mimetype != "application/json":
        raise RequestError(415, "JSON expected.")
    try:
        body = json.loads(request.get_data())
    except (ValueError, RecursionError):
        raise RequestError(400, "Invalid JSON.")
    if not isinstance(body, dict):
        raise RequestError(400, "Invalid JSON.")
    return body


def site_page(site_folder, path):
    """Donne un fichier de dist, comme GitHub Pages : /music/ = music/index.html."""
    folder = safe_join(str(site_folder), path) if site_folder else None
    if folder is None or path.startswith("api/"):
        return error_message(404)
    if path and not path.endswith("/") and os.path.isdir(folder):
        query = f"?{request.query_string.decode('ascii', 'ignore')}" if request.query_string else ""
        return redirect(f"/{path.strip('/')}/{query}", 301)
    if not path or path.endswith("/"):
        path += "index.html"
    # Les fichiers de assets/ changent de nom à chaque version : cache d'un an.
    seconds = 31_536_000 if path.startswith("assets/") else 600
    return send_from_directory(site_folder, path, max_age=seconds)


def error_message(status, message=None):
    message = message or ERROR_MESSAGES.get(status, "Invalid request.")
    return jsonify(message=message), status


def error_reply(error):
    if isinstance(error, RequestError):
        return error_message(error.status, str(error))
    if isinstance(error, HTTPException) and error.code < 400:
        return error  # Redirection automatique, ex. //music/ vers /music/
    if isinstance(error, HTTPException) and error.code < 500:
        return error_message(error.code)
    # Détail dans le journal du serveur seulement, jamais au navigateur.
    current_app.logger.error("Unexpected error", exc_info=error)
    return error_message(500, "Something went wrong.")


def add_headers(response):
    response.headers.update(SECURITY_HEADERS)
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def create_online_app():
    """Point d'entrée de Gunicorn sur Render.

    MEILY_DATABASE est obligatoire : sans disque persistant, les demandes
    seraient perdues à chaque déploiement. Mieux vaut refuser de démarrer.
    """
    database = os.environ.get("MEILY_DATABASE")
    if not database:
        raise RuntimeError("MEILY_DATABASE is missing: set the path of the SQLite file.")
    if not (SITE_FOLDER / "index.html").is_file():
        raise RuntimeError("The dist folder is missing: run npm run build first.")
    storage.open_database(database).close()
    return create_app(database, SITE_FOLDER, online=True,
                      notify=notification.create_notifier())


def create_server(database_path, port):
    """Serveur local, accessible depuis cet ordinateur uniquement."""
    return make_server("127.0.0.1", port, create_app(Path(database_path)), threaded=True)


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
