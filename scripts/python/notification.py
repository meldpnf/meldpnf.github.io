"""Meily Lab — e-mail d'alerte quand une demande vient d'être enregistrée.

Le message ne contient ni les coordonnées du client ni ses réponses.
L'envoi se fait à part, après l'enregistrement : s'il échoue, la demande est
déjà dans SQLite et la personne reçoit quand même sa confirmation.

Réglages, à saisir dans Render seulement (jamais dans le dépôt) :
NOTIFY_GMAIL_ADDRESS, NOTIFY_GMAIL_APP_PASSWORD, NOTIFY_TO.
"""

import logging
import os
import smtplib
import ssl
import threading
from email.message import EmailMessage

logger = logging.getLogger("meily.notification")
SETTINGS = ("NOTIFY_GMAIL_ADDRESS", "NOTIFY_GMAIL_APP_PASSWORD", "NOTIFY_TO")
TIMEOUT_SECONDS = 15


def build_message(sender, recipient):
    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = "Meily Lab : nouvelle demande MUSIC"
    message.set_content("Une nouvelle demande MUSIC a été enregistrée.\n")
    return message


def send(sender, password, recipient):
    """Envoie l'alerte. Une erreur est notée dans le journal, jamais propagée."""
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=TIMEOUT_SECONDS,
                              context=ssl.create_default_context()) as gmail:
            gmail.login(sender, password)
            gmail.send_message(build_message(sender, recipient))
    except Exception as error:
        # Le type seulement : le texte de l'erreur peut contenir une adresse.
        logger.error("Notification not sent (%s). The request is saved.",
                     type(error).__name__)


def create_notifier():
    """Renvoie la fonction qui lance l'alerte, ou None si un réglage manque."""
    values = [os.environ.get(name, "").strip() for name in SETTINGS]
    if not all(values):
        logger.warning("Email notifications are off: settings are missing.")
        return None

    def notify():
        threading.Thread(target=send, args=values).start()
    return notify
