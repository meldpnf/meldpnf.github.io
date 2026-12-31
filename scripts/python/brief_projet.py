"""Meily Lab — questionnaire MUSIC (version terminal).

Spécification : docs/specifications/music-questionnaire.md
Les références MUS-xx renvoient aux règles de ce document.
Version locale : après confirmation, la demande est enregistrée dans la base
SQLite (voir music_storage.py). Rien n'est envoyé en ligne.
"""

import copy
import sqlite3
from contextlib import closing
from decimal import Decimal, InvalidOperation

from music_storage import DEFAULT_DATABASE, open_database, save_music_request

# ---------------------------------------------------------------------------
# Options proposées (interface en anglais)
# ---------------------------------------------------------------------------

CATEGORIES = ["Music", "Visuals", "Social", "Dev", "QA"]
PROJECT_TYPES = ["Single track", "Multiple tracks", "Not sure yet"]
YES_NO = ["Yes", "No"]
YES_NO_UNSURE = ["Yes", "No", "Not sure yet"]
DURATION_PREFERENCES = ["Specific duration", "No preference", "Not sure yet"]
VOLUME_SCOPES = ["Overall volume", "Volume per activity"]
VOLUME_TYPES = ["Number of tracks", "Total duration", "Not sure yet"]
USES = ["Physical venues", "Digital content", "Advertising", "Events",
        "Personal use", "Other"]
DIGITAL_PLATFORMS = ["Social media", "Website", "Videos / Streaming",
                     "Podcasts", "Apps / Video games", "Other"]
ADVERTISING_CHANNELS = ["Social media", "Online advertising", "Television",
                        "Radio", "Cinema", "Other"]
EVENT_TYPES = ["Private event", "Public event", "Corporate event", "Other"]
EVENT_FREQUENCIES = ["One-time", "Recurring"]
LICENCE_DURATIONS = ["One-time use", "1 month", "3 months", "6 months",
                     "1 year", "Unlimited duration", "Custom duration",
                     "To be discussed"]
EXCLUSIVITY_CHOICES = ["Yes", "No", "To be discussed"]
SERVICE_TYPES = ["One-time delivery", "Recurring deliveries", "To be discussed"]
DELIVERY_FREQUENCIES = ["Weekly", "Monthly", "Every 3 months", "Other",
                        "To be discussed"]
LIBRARY_EVOLUTIONS = ["Expand my existing library",
                      "Replace my entire library", "To be discussed"]
DEADLINE_CHOICES = ["Yes", "No, I'm flexible"]
CURRENCIES = ["EUR", "USD", "GBP", "Other"]
DEFAULT_CURRENCY = "EUR"
BUDGET_SCOPES = ["Per delivery", "Whole project"]

STEP_TITLES = ["Project", "Music requirements", "Usage & licensing",
               "Delivery & budget", "Contact"]

RECURRING = "Recurring deliveries"
MAX_TRACK_COUNT = 999  # Même limite que dans schema.sql.
CLEAR = "-"  # Tapé lors d'une modification : vide un champ facultatif.

# ---------------------------------------------------------------------------
# Textes affichés
# ---------------------------------------------------------------------------

INTRODUCTION = """
I direct each project using AI tools such as Suno, then select, edit and
refine the music myself.

Commercial use depends on the agreed licence. Copyright protection and
absolute uniqueness cannot be guaranteed. Public playback may involve
additional royalties or licensing fees.

Your answers will help me prepare a personalised quote. No payment or
commitment is required.
"""

# MUS-03 : textes informatifs, à relire et à vérifier avant publication.
LICENSING_INFO = {
    "Creative process": (
        "I direct each project using AI tools such as Suno. I define the\n"
        "musical direction, select the best results, then edit and refine\n"
        "the audio myself. The Suno plan used for your project determines\n"
        "which rights are available."
    ),
    "Commercial use": (
        "The uses allowed for your music will be specified in your quote,\n"
        "based on the rights actually available.\n"
        "Suno's terms: https://suno.com/terms"
    ),
    "Copyright & exclusivity": (
        "If we agree on exclusivity, I commit not to offer or license the\n"
        "same recording to other clients during your licence. However,\n"
        "absolute uniqueness and copyright protection cannot be guaranteed."
    ),
    "Public performance & royalties": (
        "Playing music in public may require additional authorisations or\n"
        "royalties, depending on the country and the type of use. No\n"
        "exemption can be promised."
    ),
    "Quotes & commitments": (
        "This request is free and without commitment. Final terms will be\n"
        "provided before any order."
    ),
}

EXCLUSIVITY_HELP = ("If we agree on exclusivity, I won't offer or license the "
                    "same recording to other clients during your licence.")

# ---------------------------------------------------------------------------
# Fonctions de saisie réutilisables (MUS-02, MUS-34)
# Chacune redemande tant que la réponse est invalide.
# « default » = réponse déjà donnée : Entrée permet de la garder.
# ---------------------------------------------------------------------------


def show_error(message):
    print(f"  ! {message}")


def keep_hint(default, optional=False):
    """Texte d'aide affiché à côté de la question."""
    if default is not None:
        hint = f" [Enter to keep: {default}"
        if optional:
            hint += f" / '{CLEAR}' to clear"
        return hint + "]"
    if optional:
        return " (optional, press Enter to skip)"
    return ""


def ask_text(question, optional=False, default=None):
    """Texte libre. Renvoie None si un champ facultatif est laissé vide."""
    while True:
        answer = input(f"{question}{keep_hint(default, optional)}: ").strip()
        if answer == "":
            if default is not None:
                return default
            if optional:
                return None
            show_error("This answer is required.")
        elif optional and answer == CLEAR:
            return None
        else:
            return answer


def print_options(options):
    for number, option in enumerate(options, start=1):
        print(f"  {number}. {option}")


def match_option(answer, options):
    """Accepte le numéro de l'option ou son texte (majuscules ignorées)."""
    if answer.isdigit():
        index = int(answer) - 1
        if 0 <= index < len(options):
            return options[index]
        return None
    for option in options:
        if option.lower() == answer.lower():
            return option
    return None


def ask_choice(question, options, default=None, optional=False):
    """Un seul choix dans une liste numérotée."""
    if default not in options:
        default = None
    print(question)
    print_options(options)
    while True:
        answer = input(f"Your choice{keep_hint(default, optional)}: ").strip()
        if answer == "":
            if default is not None:
                return default
            if optional:
                return None
            show_error("Please choose an option.")
            continue
        if optional and answer == CLEAR:
            return None
        choice = match_option(answer, options)
        if choice is None:
            show_error(f"Please enter a number between 1 and {len(options)}.")
        else:
            return choice


def ask_multiple_choices(question, options, default=None):
    """Au moins un choix, numéros séparés par des virgules (ex. : 1, 3)."""
    if default:
        default = [option for option in default if option in options] or None
    print(question)
    print_options(options)
    hint = f" [Enter to keep: {', '.join(default)}]" if default else ""
    while True:
        answer = input(f"One or more numbers, separated by commas{hint}: ")
        if answer.strip() == "" and default:
            return default
        parts = [part.strip() for part in answer.split(",") if part.strip()]
        if not parts:
            show_error("Please choose at least one option.")
            continue
        chosen = []
        invalid = []
        for part in parts:
            option = match_option(part, options)
            if option is None:
                invalid.append(part)
            elif option not in chosen:
                chosen.append(option)
        if invalid:
            show_error(f"Unknown choice: {', '.join(invalid)}. "
                       f"Use numbers between 1 and {len(options)}.")
        else:
            # Toujours dans l'ordre de la liste, quel que soit l'ordre tapé.
            return [option for option in options if option in chosen]


def ask_integer(question, minimum, maximum=None, default=None):
    """Nombre entier, au minimum « minimum » (et au maximum « maximum »)."""
    while True:
        answer = input(f"{question}{keep_hint(default)}: ").strip()
        if answer == "" and default is not None:
            return default
        try:
            number = int(answer)
        except ValueError:
            show_error("Please enter a whole number, using digits only.")
            continue
        if number < minimum:
            show_error(f"Please enter a number of at least {minimum}.")
        elif maximum is not None and number > maximum:
            show_error(f"Please enter a number between {minimum} and {maximum}.")
        else:
            return number


def ask_duration(big_unit, small_unit, default=None):
    """Durée en deux parties (ex. : Minutes + Seconds, Hours + Minutes).

    Pas de maximum pour la grande unité (un morceau peut dépasser 59 min).
    La petite unité va de 0 à 59. La durée totale doit être supérieure à 0.
    """
    big_key, small_key = big_unit.lower(), small_unit.lower()
    default = default or {}
    while True:
        big = ask_integer(big_unit, 0, default=default.get(big_key))
        small = ask_integer(small_unit, 0, 59, default=default.get(small_key))
        if big == 0 and small == 0:
            show_error("The duration must be greater than zero.")
            default = {}
        else:
            return {big_key: big, small_key: small}


def email_error(email):
    """Renvoie le problème trouvé dans l'adresse, ou None si elle est valide."""
    if " " in email:
        return "An email address cannot contain spaces."
    if email.count("@") != 1:
        return "An email address must contain exactly one '@'."
    local_part, domain = email.split("@")
    if not local_part:
        return "Something is missing before the '@'."
    if not domain:
        return "Something is missing after the '@'."
    if ".." in email:
        return "An email address cannot contain two dots in a row."
    if local_part.startswith(".") or local_part.endswith("."):
        return "The part before the '@' cannot start or end with a dot."
    if "." not in domain:
        return "The part after the '@' must contain a dot (e.g. example.com)."
    labels = domain.split(".")
    for label in labels:
        if (not label or label.startswith("-") or label.endswith("-")
                or not all(char.isalnum() or char == "-" for char in label)):
            return "The part after the '@' is not a valid domain."
    if len(labels[-1]) < 2 or not labels[-1].isalpha():
        return "The address must end with an extension such as .com or .fr."
    return None


def ask_email(default=None):
    while True:
        email = ask_text("Email address", default=default)
        error = email_error(email)
        if error is None:
            return email
        show_error(error)
        default = None


def parse_amount(text):
    """Convertit « 1500 », « 1 500 » ou « 1500,50 » en Decimal.

    Decimal évite les erreurs d'arrondi des nombres à virgule (float).
    Lève ValueError si le montant n'est pas valide.
    """
    cleaned = text.replace(" ", "").replace(",", ".")
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        raise ValueError("Please enter an amount using digits, e.g. 1500 or 1500.50.")
    if not amount.is_finite() or amount <= 0:
        raise ValueError("The amount must be greater than zero.")
    if amount.as_tuple().exponent < -2:
        raise ValueError("Please use at most two decimal places.")
    return amount


def ask_amount(question, default=None):
    """Montant facultatif : renvoie None si la personne passe la question."""
    shown_default = str(default) if default is not None else None
    while True:
        answer = ask_text(question, optional=True, default=shown_default)
        if answer is None:
            return None
        try:
            return parse_amount(answer)
        except ValueError as error:
            show_error(str(error))
            shown_default = None


# ---------------------------------------------------------------------------
# Étape 1 — Project (MUS-04, MUS-05)
# ---------------------------------------------------------------------------


def ask_project(previous=None):
    previous = previous or {}
    project = {
        "description": ask_text("What is your project or business activity?",
                                default=previous.get("description")),
    }
    print("(A music library counts as Multiple tracks.)")
    project["project_type"] = ask_choice(
        "What kind of music project do you have in mind?",
        PROJECT_TYPES, previous.get("project_type"))
    return project


# ---------------------------------------------------------------------------
# Étape 2 — Music requirements (MUS-06 à MUS-14)
# ---------------------------------------------------------------------------


def ask_music_details(previous=None):
    """MUS-06 : questions communes, posées une fois ou par activité."""
    previous = previous or {}
    details = {
        "musical_style": ask_text("Musical style & atmosphere",
                                  default=previous.get("musical_style")),
        "musical_references": ask_text("Musical references", optional=True,
                                       default=previous.get("musical_references")),
        "specific_requirements": ask_choice(
            "Do you have any specific musical or technical requirements?",
            YES_NO_UNSURE, previous.get("specific_requirements")),
    }
    if details["specific_requirements"] == "Yes":
        details["requirements_details"] = ask_text(
            "Please describe your requirements",
            default=previous.get("requirements_details"))
    return details


def ask_single_track(previous):
    """MUS-07 : un seul morceau, durée facultative."""
    music = {"track_count": 1}
    music["duration_preference"] = ask_choice(
        "Do you have a duration in mind?", DURATION_PREFERENCES,
        previous.get("duration_preference"))
    if music["duration_preference"] == "Specific duration":
        music["duration"] = ask_duration("Minutes", "Seconds",
                                         previous.get("duration"))
    music.update(ask_music_details(previous))
    return music


def ask_activity(number, previous=None):
    """MUS-09 : une activité avec ses propres réponses musicales."""
    previous = previous or {}
    print(f"\nActivity {number}")
    activity = {"name": ask_text("Activity or context (e.g. relaxation, restaurant "
                                 "ambience, boxing classes, TikTok videos)",
                                 default=previous.get("name"))}
    activity.update(ask_music_details(previous))
    if "volume" in previous:
        activity["volume"] = previous["volume"]  # Reste lié à son activité.
    return activity


def choose_activity(activities, question):
    """Renvoie la position (index) de l'activité choisie."""
    labels = [f"Activity {number}: {activity['name']}"
              for number, activity in enumerate(activities, start=1)]
    return labels.index(ask_choice(question, labels))


def manage_activities(activities):
    """MUS-09 : ajouter, modifier ou retirer des activités (au moins une)."""
    while True:
        print("\nYour activities:")
        print_options([activity["name"] for activity in activities])
        actions = ["Add another activity", "Edit an activity"]
        if len(activities) > 1:
            actions.append("Remove activity")
        actions.append("Continue")
        action = ask_choice("What would you like to do?", actions)
        if action == "Add another activity":
            activities.append(ask_activity(len(activities) + 1))
        elif action == "Edit an activity":
            index = choose_activity(activities, "Which activity?")
            activities[index] = ask_activity(index + 1, activities[index])
        elif action == "Remove activity":
            index = choose_activity(activities, "Which activity should be removed?")
            removed = activities.pop(index)
            print(f"Activity removed: {removed['name']}")
        else:
            return activities


def ask_volume(previous=None):
    """MUS-14 : « Not sure yet » est conservé tel quel, jamais converti en 0."""
    previous = previous or {}
    volume = {"type": ask_choice("How much music do you need?", VOLUME_TYPES,
                                 previous.get("type"))}
    if volume["type"] == "Number of tracks":
        volume["track_count"] = ask_integer("Approximate number of tracks", 1,
                                            MAX_TRACK_COUNT,
                                            default=previous.get("track_count"))
    elif volume["type"] == "Total duration":
        volume["duration"] = ask_duration("Hours", "Minutes",
                                          previous.get("duration"))
    return volume


def ask_multiple_tracks(previous, first_activity_defaults):
    """MUS-09 à MUS-13 : activités puis volume global ou par activité."""
    activities = copy.deepcopy(previous.get("activities", []))
    if not activities:
        activities = [ask_activity(1, first_activity_defaults)]
    activities = manage_activities(activities)
    music = {"activities": activities}

    previous_scope = previous.get("volume_scope")
    if len(activities) == 1:
        scope = "Overall volume"  # MUS-10
        print("\nVolume: Overall volume (one activity).")
    else:
        scope = ask_choice("How would you like to define the amount of music needed?",
                           VOLUME_SCOPES, previous_scope)  # MUS-11
    music["volume_scope"] = scope

    if scope == "Overall volume":  # MUS-12
        # Décision : en revenant au volume global, on redemande la valeur.
        default = None
        if previous_scope == "Overall volume":
            default = previous.get("overall_volume")
        music["overall_volume"] = ask_volume(default)
        for activity in activities:
            activity.pop("volume", None)  # Volumes par activité inapplicables.
    else:  # MUS-13
        for activity in activities:
            print(f"\nVolume for: {activity['name']}")
            activity["volume"] = ask_volume(activity.get("volume"))
    return music


def ask_music_requirements(project_type, previous=None):
    """Choisit le parcours selon le type de projet (MUS-07, 08, 09).

    En cas de changement de type, les réponses musicales encore pertinentes
    sont reprises comme valeurs par défaut (MUS-31).
    """
    previous = previous or {}
    if "activities" in previous:
        details_defaults = previous["activities"][0]
    else:
        details_defaults = previous
    if project_type == "Single track":
        return ask_single_track(details_defaults)
    if project_type == "Multiple tracks":
        previous_multiple = previous if "activities" in previous else {}
        return ask_multiple_tracks(previous_multiple, details_defaults)
    return ask_music_details(details_defaults)  # MUS-08 : Not sure yet


# ---------------------------------------------------------------------------
# Étape 3 — Usage & licensing (MUS-15 à MUS-25)
# ---------------------------------------------------------------------------


def ask_library_evolution(default=None):
    """MUS-25 : facultatif, seulement pour Multiple tracks + livraisons récurrentes."""
    return ask_choice("How would you like your music library to evolve?",
                      LIBRARY_EVOLUTIONS, default, optional=True)


def ask_usage(project_type, previous=None):
    previous = previous or {}
    usage = {"uses": ask_multiple_choices("How will the music be used?",
                                          USES, previous.get("uses"))}
    uses = usage["uses"]
    if "Physical venues" in uses:  # MUS-16
        usage["number_of_locations"] = ask_integer(
            "Number of locations", 1,
            default=previous.get("number_of_locations"))
    if "Digital content" in uses:  # MUS-17
        usage["digital_platforms"] = ask_multiple_choices(
            "Where will the music be used?", DIGITAL_PLATFORMS,
            previous.get("digital_platforms"))
        usage["monetised"] = ask_choice("Will the content be monetised?",
                                        YES_NO, previous.get("monetised"))
    if "Advertising" in uses:  # MUS-18
        usage["advertising_channels"] = ask_multiple_choices(
            "Where will the advertisement be broadcast?", ADVERTISING_CHANNELS,
            previous.get("advertising_channels"))
    if "Events" in uses:  # MUS-19
        usage["event_type"] = ask_choice("What type of event is it?",
                                         EVENT_TYPES, previous.get("event_type"))
        usage["event_frequency"] = ask_choice(
            "Is this a one-time or recurring event?", EVENT_FREQUENCIES,
            previous.get("event_frequency"))
    usage["additional_usage_info"] = ask_text(  # MUS-20
        "Additional usage information", optional=True,
        default=previous.get("additional_usage_info"))

    # Conditions communes au projet entier (MUS-21 à MUS-25)
    usage["licence_duration"] = ask_choice(
        "How long do you intend to use the music?", LICENCE_DURATIONS,
        previous.get("licence_duration"))
    if usage["licence_duration"] == "Custom duration":
        usage["custom_duration"] = ask_text("Please specify the duration",
                                            default=previous.get("custom_duration"))
    print(EXCLUSIVITY_HELP)
    usage["exclusivity"] = ask_choice(
        "Would you like the music to be reserved exclusively for your project?",
        EXCLUSIVITY_CHOICES, previous.get("exclusivity"))
    usage["service_type"] = ask_choice(
        "What type of service are you looking for?", SERVICE_TYPES,
        previous.get("service_type"))
    if usage["service_type"] == RECURRING:
        usage["delivery_frequency"] = ask_choice(
            "How often would you like to receive new music?",
            DELIVERY_FREQUENCIES, previous.get("delivery_frequency"))
        if usage["delivery_frequency"] == "Other":
            usage["frequency_details"] = ask_text(
                "Please specify the frequency",
                default=previous.get("frequency_details"))
        if project_type == "Multiple tracks":
            usage["library_evolution"] = ask_library_evolution(
                previous.get("library_evolution"))
    return usage


# ---------------------------------------------------------------------------
# Étape 4 — Delivery & budget (MUS-26, MUS-27)
# ---------------------------------------------------------------------------


def ask_budget_scope(default=None):
    """Décision 1 : pour les livraisons récurrentes, préciser la portée du budget."""
    return ask_choice("Does this budget apply per delivery or to the whole project?",
                      BUDGET_SCOPES, default)


def ask_budget(service_type, previous=None):
    """MUS-27 : facultatif. Renvoie None si aucun budget n'est indiqué."""
    previous = previous or {}
    amount = ask_amount("Do you have a budget in mind? Amount",
                        previous.get("amount"))
    if amount is None:
        return None
    budget = {"amount": amount,
              "currency": ask_choice("Currency", CURRENCIES,
                                     previous.get("currency", DEFAULT_CURRENCY))}
    if budget["currency"] == "Other":
        budget["other_currency"] = ask_text("Please specify the currency",
                                            default=previous.get("other_currency"))
    if service_type == RECURRING:
        budget["scope"] = ask_budget_scope(previous.get("scope"))
    return budget


def ask_delivery(service_type, previous=None):
    previous = previous or {}
    delivery = {"has_deadline": ask_choice("Do you have a delivery deadline?",
                                           DEADLINE_CHOICES,
                                           previous.get("has_deadline"))}
    if delivery["has_deadline"] == "Yes":
        if service_type == RECURRING:
            print("For recurring deliveries, this is the deadline of the first delivery.")
        delivery["deadline"] = ask_text(
            "Exact or approximate deadline (e.g. 15 March 2027, Around March)",
            default=previous.get("deadline"))
    delivery["budget"] = ask_budget(service_type, previous.get("budget"))
    return delivery


# ---------------------------------------------------------------------------
# Étape 5 — Contact (MUS-28)
# ---------------------------------------------------------------------------


def ask_contact(previous=None):
    previous = previous or {}
    return {
        "full_name": ask_text("Full name", default=previous.get("full_name")),
        "email": ask_email(previous.get("email")),
        "company": ask_text("Company / Organisation", optional=True,
                            default=previous.get("company")),
        "additional_info": ask_text("Additional information", optional=True,
                                    default=previous.get("additional_info")),
    }


# ---------------------------------------------------------------------------
# Déroulement des étapes et cohérence des réponses (MUS-31)
# ---------------------------------------------------------------------------


def print_step(number):
    print(f"\n=== Step {number}/{len(STEP_TITLES)} — {STEP_TITLES[number - 1]} ===")


def run_step(request, number):
    """Pose les questions d'une étape. Les réponses existantes servent de défaut."""
    print_step(number)
    if number == 1:
        request["project"] = ask_project(request.get("project"))
    elif number == 2:
        request["music"] = ask_music_requirements(
            request["project"]["project_type"], request.get("music"))
    elif number == 3:
        request["usage"] = ask_usage(request["project"]["project_type"],
                                     request.get("usage"))
    elif number == 4:
        request["delivery"] = ask_delivery(request["usage"]["service_type"],
                                           request.get("delivery"))
    else:
        request["contact"] = ask_contact(request.get("contact"))


def edit_step(request, number):
    """MUS-29 : modifier une étape depuis le récapitulatif."""
    old_project_type = request["project"]["project_type"]
    run_step(request, number)
    if number == 1 and request["project"]["project_type"] != old_project_type:
        print("\nYour project type has changed: please review your music requirements.")
        run_step(request, 2)
    update_dependent_answers(request)


def update_dependent_answers(request):
    """MUS-31 : après une modification, retirer les réponses devenues
    inapplicables et poser les questions devenues applicables."""
    usage = request["usage"]
    recurring = usage["service_type"] == RECURRING
    multiple = request["project"]["project_type"] == "Multiple tracks"

    if multiple and recurring:
        if "library_evolution" not in usage:
            print("\nOne more question about your music library:")
            usage["library_evolution"] = ask_library_evolution()
    else:
        usage.pop("library_evolution", None)

    budget = request["delivery"]["budget"]
    if budget is not None:
        if recurring and "scope" not in budget:
            print("\nOne more question about your budget:")
            budget["scope"] = ask_budget_scope()
        elif not recurring:
            budget.pop("scope", None)


def run_questionnaire():
    request = {}
    for number in range(1, len(STEP_TITLES) + 1):
        run_step(request, number)
    return request


# ---------------------------------------------------------------------------
# Récapitulatif (MUS-29, MUS-33)
# Question inapplicable = clé absente : elle n'est pas affichée.
# Champ facultatif vide = None : affiché « Not provided ».
# ---------------------------------------------------------------------------

PROJECT_LABELS = [("description", "Project or business activity"),
                  ("project_type", "Type of project")]
MUSIC_DETAILS_LABELS = [("musical_style", "Musical style & atmosphere"),
                        ("musical_references", "Musical references"),
                        ("specific_requirements", "Specific requirements"),
                        ("requirements_details", "Requirements")]
USAGE_LABELS = [("uses", "Uses"),
                ("number_of_locations", "Number of locations"),
                ("digital_platforms", "Digital content platforms"),
                ("monetised", "Monetised content"),
                ("advertising_channels", "Advertising broadcast"),
                ("event_type", "Event type"),
                ("event_frequency", "Event frequency"),
                ("additional_usage_info", "Additional usage information"),
                ("licence_duration", "Licence duration"),
                ("custom_duration", "Custom duration"),
                ("exclusivity", "Exclusivity"),
                ("service_type", "Service type"),
                ("delivery_frequency", "Delivery frequency"),
                ("frequency_details", "Frequency details"),
                ("library_evolution", "Library evolution")]
DELIVERY_LABELS = [("has_deadline", "Delivery deadline"),
                   ("deadline", "Deadline details")]
CONTACT_LABELS = [("full_name", "Full name"),
                  ("email", "Email address"),
                  ("company", "Company / Organisation"),
                  ("additional_info", "Additional information")]


def display_value(value):
    if value is None:
        return "Not provided"
    if isinstance(value, list):
        return ", ".join(value)
    return str(value)


def format_duration(duration):
    """{"minutes": 3, "seconds": 30} -> « 3 minutes 30 seconds »."""
    return " ".join(f"{value} {unit}" for unit, value in duration.items())


def format_volume(volume):
    if volume["type"] == "Number of tracks":
        return f"{volume['track_count']} track(s) (approximate)"
    if volume["type"] == "Total duration":
        return f"Total duration: {format_duration(volume['duration'])}"
    return volume["type"]  # Not sure yet


def format_budget(budget):
    if budget is None:
        return "Not provided"
    currency = budget.get("other_currency", budget["currency"])
    text = f"{budget['amount']} {currency}"
    if "scope" in budget:
        text += f" ({budget['scope'].lower()})"
    return text


def line(label, value, indent="  "):
    return f"{indent}{label}: {value}"


def section_lines(data, labels, indent="  "):
    """Une ligne par réponse présente, dans l'ordre des libellés."""
    return [line(label, display_value(data[key]), indent)
            for key, label in labels if key in data]


def music_lines(project_type, music):
    if project_type != "Multiple tracks":
        lines = []
        if project_type == "Single track":
            lines.append(line("Number of tracks", music["track_count"]))
            lines.append(line("Duration", music["duration_preference"]))
            if "duration" in music:
                lines.append(line("Specific duration",
                                  format_duration(music["duration"])))
        return lines + section_lines(music, MUSIC_DETAILS_LABELS)

    lines = [line("Volume", music["volume_scope"])]
    if "overall_volume" in music:
        lines.append(line("Overall volume", format_volume(music["overall_volume"])))
    for number, activity in enumerate(music["activities"], start=1):
        lines.append(f"  Activity {number}: {activity['name']}")
        lines += section_lines(activity, MUSIC_DETAILS_LABELS, indent="    ")
        if "volume" in activity:
            lines.append(line("Volume", format_volume(activity["volume"]), "    "))
    return lines


def summary_sections(request):
    """Récapitulatif : une liste (titre de l'étape, lignes) par étape."""
    delivery = request["delivery"]
    sections = [
        section_lines(request["project"], PROJECT_LABELS),
        music_lines(request["project"]["project_type"], request["music"]),
        section_lines(request["usage"], USAGE_LABELS),
        section_lines(delivery, DELIVERY_LABELS)
        + [line("Budget", format_budget(delivery["budget"]))],
        section_lines(request["contact"], CONTACT_LABELS),
    ]
    return list(zip(STEP_TITLES, sections))


def build_summary(request):
    """Construit le texte du récapitulatif, organisé par étape."""
    text = ["\n=== Project summary ==="]
    for number, (title, lines) in enumerate(summary_sections(request), start=1):
        text.append(f"\n{number}. {title}")
        text.extend(lines)
    return "\n".join(text)


def review_request(request):
    """MUS-29 : relire, modifier une étape, puis confirmer."""
    actions = [f"Edit: {title}" for title in STEP_TITLES] + ["Confirm my request"]
    while True:
        print(build_summary(request))
        print()
        action = ask_choice("Would you like to edit a step or confirm?", actions)
        if action == "Confirm my request":
            return
        edit_step(request, actions.index(action) + 1)


# ---------------------------------------------------------------------------
# Accès et introduction (MUS-01, MUS-03)
# ---------------------------------------------------------------------------


def choose_category():
    """MUS-01 : seule la catégorie Music est disponible dans cette version."""
    while True:
        category = ask_choice("What type of project are you interested in?",
                              CATEGORIES)
        if category == "Music":
            return category
        print(f"\nThe {category} questionnaire is not available yet. "
              "Only Music is available in this version.\n")


def show_licensing_info():
    topics = list(LICENSING_INFO) + ["Back"]
    while True:
        topic = ask_choice("\nLearn more about music licensing:", topics)
        if topic == "Back":
            return
        print(f"\n--- {topic} ---\n{LICENSING_INFO[topic]}")


def show_introduction():
    print(INTRODUCTION)
    options = ["Start my project", "Learn more about music licensing"]
    while ask_choice("What would you like to do?", options) != "Start my project":
        show_licensing_info()


def save_request(request, database_path):
    """Renvoie l'identifiant de la demande, ou None si rien n'est enregistré."""
    try:
        with closing(open_database(database_path)) as connection:
            return save_music_request(connection, request)
    except (sqlite3.Error, OSError, OverflowError) as error:
        show_error(f"Your request could not be saved ({error}).")
        print("Nothing has been saved, but your answers are still here. Edit a step "
              "or confirm\nagain to retry, or press Ctrl+C to quit.")
        return None


def main(database_path=DEFAULT_DATABASE):
    print("Meily Lab — Project request (press Ctrl+C at any time to quit)\n")
    try:
        choose_category()
        show_introduction()
        request = run_questionnaire()
        request_id = None
        while request_id is None:
            review_request(request)
            request_id = save_request(request, database_path)
    except (KeyboardInterrupt, EOFError):
        print("\n\nQuestionnaire interrupted. Nothing has been sent or saved.")
        return
    # MUS-30
    print("\nThank you! Your request has been reviewed and confirmed.")
    print("Submitting this request does not commit you to any purchase.")
    print(f"Note: request no. {request_id} is saved in the local database. "
          "Nothing has been sent online.")


# Lance le questionnaire seulement si le fichier est exécuté directement
# (pas s'il est importé, par exemple par un futur fichier de tests).
if __name__ == "__main__":
    main()
