"""Meily Lab — enregistrement d'une demande MUSIC dans SQLite.

Convertit les réponses de brief_projet.py vers les tables de
database/schema.sql (spécification, section 8 bis).
Question inapplicable ou facultative sans réponse = NULL.
"""

import sqlite3
from pathlib import Path

DATABASE_FOLDER = Path(__file__).resolve().parents[2] / "database"
SCHEMA_PATH = DATABASE_FOLDER / "schema.sql"
DEFAULT_DATABASE = DATABASE_FOLDER / "meily-lab.db"

SECONDS_PER_UNIT = {"hours": 3600, "minutes": 60, "seconds": 1}


def open_database(path=DEFAULT_DATABASE):
    """Ouvre la base et crée les tables manquantes. Ne modifie pas les autres."""
    connection = sqlite3.connect(path)
    try:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        # Sans cette ligne, SQLite ne vérifie pas les clés étrangères.
        connection.execute("PRAGMA foreign_keys = ON")
    except BaseException:
        connection.close()
        raise
    return connection


def save_music_request(connection, request):
    """Enregistre la demande complète et renvoie son identifiant.

    Tout se passe dans une transaction : en cas d'erreur, rien n'est gardé.
    """
    with connection:  # COMMIT si tout réussit, ROLLBACK en cas d'erreur.
        connection.execute("BEGIN IMMEDIATE")
        client_id = find_or_create_client(connection, request["contact"])
        request_id = insert(connection, "requests",
                            {"client_id": client_id, "category": "Music"})
        insert(connection, "music_requests",
               {"request_id": request_id, **music_request_values(request)})
        for activity in activities_values(request):
            insert(connection, "music_activities",
                   {"request_id": request_id, **activity})
        for usage, channels in usages_values(request["usage"]):
            usage_id = insert(connection, "music_usages",
                              {"request_id": request_id, **usage})
            for channel in channels:
                insert(connection, "music_usage_channels",
                       {"usage_id": usage_id, "channel": channel})
    return request_id


def insert(connection, table, values):
    """Ajoute une ligne et renvoie son identifiant.

    Les noms de table et de colonnes viennent de ce fichier, jamais de la
    personne. Ses réponses passent par les « ? », donc sans risque d'injection.
    """
    columns = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    cursor = connection.execute(
        f"INSERT INTO {table} ({columns}) VALUES ({marks})", tuple(values.values()))
    return cursor.lastrowid


def find_or_create_client(connection, contact):
    """MUS-28 : même e-mail normalisé = même client, fiche non modifiée.

    Classement interne uniquement : un e-mail ne prouve pas l'identité et ne
    doit jamais donner accès aux anciennes demandes.
    """
    email = contact["email"].strip()
    # Même expression que l'index unique clients_email_unique de schema.sql.
    existing = connection.execute(
        "SELECT client_id FROM clients WHERE lower(trim(email)) = lower(trim(?))",
        (email,)).fetchone()
    if existing:
        return existing[0]
    return insert(connection, "clients", {"full_name": contact["full_name"],
                                          "email": email,
                                          "organization": contact["company"]})


# ---------------------------------------------------------------------------
# Conversion des réponses en valeurs de colonnes
# ---------------------------------------------------------------------------


def to_seconds(duration):
    """{"minutes": 3, "seconds": 42} -> 222. None reste None."""
    if duration is None:
        return None
    return sum(value * SECONDS_PER_UNIT[unit] for unit, value in duration.items())


def volume_values(volume):
    volume = volume or {}
    return {"volume_type": volume.get("type"),
            "track_count": volume.get("track_count"),
            "duration_seconds": to_seconds(volume.get("duration"))}


def music_request_values(request):
    project, music = request["project"], request["music"]
    usage, delivery = request["usage"], request["delivery"]
    budget = delivery["budget"] or {}
    if project["project_type"] == "Single track":
        volume = {"track_count": music["track_count"],
                  "duration_seconds": to_seconds(music.get("duration"))}
    else:
        volume = volume_values(music.get("overall_volume"))
    return {
        "project_description": project["description"],
        "project_type": project["project_type"],
        "volume_scope": music.get("volume_scope"),
        **volume,
        "duration_preference": music.get("duration_preference"),
        "licence_duration": usage["licence_duration"],
        "licence_duration_details": usage.get("custom_duration"),
        "exclusivity": usage["exclusivity"],
        "service_type": usage["service_type"],
        "delivery_frequency": usage.get("delivery_frequency"),
        "delivery_frequency_details": usage.get("frequency_details"),
        "library_evolution": usage.get("library_evolution"),
        "delivery_deadline": delivery.get("deadline"),
        "budget_amount": float(budget["amount"]) if budget else None,
        "budget_currency": budget.get("currency"),
        "budget_currency_details": budget.get("other_currency"),
        "budget_scope": budget.get("scope"),
        "additional_usage_information": usage["additional_usage_info"],
        "additional_information": request["contact"]["additional_info"],
    }


def activities_values(request):
    """Une ligne par activité. Sans activité : une seule ligne, sans nom."""
    music = request["music"]
    return [{"activity_name": activity.get("name"),
             "musical_style": activity["musical_style"],
             "musical_references": activity["musical_references"],
             "specific_requirements": activity["specific_requirements"],
             "requirements_details": activity.get("requirements_details"),
             **volume_values(activity.get("volume"))}
            for activity in music.get("activities", [music])]


def usages_values(usage):
    """Pour chaque usage choisi : ses colonnes et la liste de ses canaux."""
    result = []
    for usage_type in usage["uses"]:
        values, channels = {"usage_type": usage_type}, []
        if usage_type == "Physical venues":
            values["location_count"] = usage["number_of_locations"]
        elif usage_type == "Digital content":
            values["is_monetised"] = 1 if usage["monetised"] == "Yes" else 0
            channels = usage["digital_platforms"]
        elif usage_type == "Advertising":
            channels = usage["advertising_channels"]
        elif usage_type == "Events":
            values["event_type"] = usage["event_type"]
            values["event_frequency"] = usage["event_frequency"]
        result.append((values, channels))
    return result
