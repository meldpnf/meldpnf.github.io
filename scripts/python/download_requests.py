"""Meily Lab — copie la base de production sur cet ordinateur, en lecture seule.

Lancer depuis la racine du projet : npm run requests

La copie passe par SSH (connexion chiffrée, réservée à ta clé). Elle est rangée
dans ~/meily-lab-private, hors du projet : Git ne peut donc pas la prendre.
La base de production est seulement lue, jamais modifiée.
Voir docs/deployment-render.md.
"""

import os
import re
import sqlite3
import subprocess
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
PRIVATE_FOLDER = Path.home() / "meily-lab-private"
ADDRESS = re.compile(r"srv-[a-z0-9-]+@ssh\.[a-z]+\.render\.com")
# Exécuté sur Render : envoie une copie cohérente, même si une demande arrive.
REMOTE_COMMAND = (
    "/opt/render/project/src/.venv/bin/python -c \"import sqlite3, sys; "
    "sys.stdout.buffer.write(sqlite3.connect("
    "'file:/var/data/meily-lab.db?mode=ro', uri=True).serialize())\"")


def read_address(env_file=ENV_FILE):
    lines = env_file.read_text(encoding="utf-8").splitlines() if env_file.exists() else []
    values = dict(line.split("=", 1) for line in lines if "=" in line)
    address = values.get("RENDER_SSH_ADDRESS", "").strip()
    if not ADDRESS.fullmatch(address):
        sys.exit("RENDER_SSH_ADDRESS est absente ou incorrecte dans .env "
                 "(exemple : srv-abc123@ssh.frankfurt.render.com).")
    return address


def save_copy(data, folder=PRIVATE_FOLDER):
    """Vérifie la copie, puis la garde lisible par toi seule, sans modification."""
    if not data:
        sys.exit("Aucune donnée reçue : rien n'a été enregistré.")
    try:
        with closing(sqlite3.connect(":memory:")) as connection:
            connection.deserialize(data)
            valid = connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            count = connection.execute("SELECT count(*) FROM requests").fetchone()[0]
    except sqlite3.Error:
        valid = False
    if not valid:
        sys.exit("La copie reçue est incomplète ou illisible : rien n'a été enregistré.")
    folder.mkdir(mode=0o700, exist_ok=True)
    folder.chmod(0o700)
    path = folder / f"requests-{datetime.now():%Y-%m-%d-%H%M%S}.db"
    with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400), "wb") as file:
        file.write(data)
    return path, count


def main():
    result = subprocess.run(["ssh", read_address(), REMOTE_COMMAND],
                            stdout=subprocess.PIPE)
    if result.returncode:
        sys.exit("Connexion ou lecture impossible : aucune copie n'a été enregistrée.")
    path, count = save_copy(result.stdout)
    print(f"{count} demande(s) copiée(s) dans {path}")
    print("Ouvre ce fichier dans VS Code, puis lance database/read_requests.sql.")


if __name__ == "__main__":
    main()
