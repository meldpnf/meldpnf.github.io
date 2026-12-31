"""Meily Lab — validation des réponses du questionnaire MUSIC web.

Le navigateur envoie des réponses brutes (du texte). Ce module applique les
règles de la spécification et renvoie la demande au même format que
brief_projet.py, prête pour music_storage.py.

Les réponses devenues inapplicables sont ignorées (MUS-31).
Les erreurs sont rangées par champ : {"contact.email": "message"}.
"""

import brief_projet as brief

STEP_KEYS = ["project", "music", "usage", "delivery", "contact"]
REQUIRED = "This answer is required."
CHOOSE_ONE = "Please choose an option."
CHOOSE_SOME = "Please choose at least one option."
# Limite technique (pas une règle métier) : évite les nombres absurdes.
MAX_NUMBER = 999_999_999


class Answers:
    """Lit les réponses brutes et note les erreurs au fur et à mesure."""

    def __init__(self, raw):
        self.raw = raw
        self.errors = {}

    def get(self, path):
        value = self.raw
        for key in path.split("."):
            if isinstance(value, list) and key.isdigit() and int(key) < len(value):
                value = value[int(key)]
            elif isinstance(value, dict):
                value = value.get(key)
            else:
                return None
        return value

    def fail(self, path, message):
        self.errors[path] = message

    def text(self, path, optional=False):
        value = self.get(path)
        value = value.strip() if isinstance(value, str) else ""
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            self.fail(path, "This text contains invalid characters.")
            return None
        if value:
            return value
        if not optional:
            self.fail(path, REQUIRED)
        return None

    def choice(self, path, options, optional=False):
        value = self.get(path)
        if value in options:
            return value
        if not (optional and value in (None, "")):
            self.fail(path, CHOOSE_ONE)
        return None

    def choices(self, path, options):
        values = self.get(path)
        if (not isinstance(values, list) or not values
                or any(value not in options for value in values)):
            self.fail(path, CHOOSE_SOME)
            return []
        return [option for option in options if option in values]

    def integer(self, path, minimum, maximum=None):
        value = self.get(path)
        try:
            number = int(value.strip()) if isinstance(value, str) else None
        except ValueError:
            number = None
        if number is None:
            self.fail(path, "Please enter a whole number, using digits only.")
        elif maximum is not None and not minimum <= number <= maximum:
            self.fail(path, f"Please enter a number between {minimum} and {maximum}.")
        elif number < minimum:
            self.fail(path, f"Please enter a number of at least {minimum}.")
        elif number > MAX_NUMBER:
            self.fail(path, "This number is too large.")
        else:
            return number
        return None

    def duration(self, prefix, big_unit, small_unit):
        """Une partie laissée vide vaut 0. Le total doit dépasser 0."""
        parts = {}
        paths = {big_unit: f"{prefix}_{big_unit}", small_unit: f"{prefix}_{small_unit}"}
        for unit, path in paths.items():
            if self.get(path) in (None, ""):
                parts[unit] = 0
            else:
                parts[unit] = self.integer(path, 0, 59 if unit == small_unit else None)
        if list(parts.values()) == [0, 0]:
            self.fail(paths[big_unit], "The duration must be greater than zero.")
        return parts


def validate(raw):
    """Renvoie (demande, erreurs). La demande vaut None s'il y a une erreur."""
    answers = Answers(raw)
    project = {
        "description": answers.text("project.description"),
        "project_type": answers.choice("project.project_type", brief.PROJECT_TYPES),
    }
    project_type = project["project_type"]
    usage = read_usage(answers, project_type)
    request = {
        "project": project,
        "music": read_music(answers, project_type),
        "usage": usage,
        "delivery": read_delivery(answers, usage["service_type"]),
        "contact": read_contact(answers),
    }
    return (None if answers.errors else request), answers.errors


def step_errors(errors, step):
    """Garde seulement les erreurs d'une étape (1 à 5)."""
    prefix = STEP_KEYS[step - 1] + "."
    return {path: text for path, text in errors.items() if path.startswith(prefix)}


# --- Étape 2 (MUS-06 à MUS-14) ---


def read_details(answers, prefix):
    details = {
        "musical_style": answers.text(f"{prefix}.musical_style"),
        "musical_references": answers.text(f"{prefix}.musical_references",
                                           optional=True),
        "specific_requirements": answers.choice(f"{prefix}.specific_requirements",
                                                brief.YES_NO_UNSURE),
    }
    if details["specific_requirements"] == "Yes":
        details["requirements_details"] = answers.text(f"{prefix}.requirements_details")
    return details


def read_volume(answers, prefix):
    volume = {"type": answers.choice(f"{prefix}.type", brief.VOLUME_TYPES)}
    if volume["type"] == "Number of tracks":
        volume["track_count"] = answers.integer(f"{prefix}.track_count", 1,
                                                brief.MAX_TRACK_COUNT)
    elif volume["type"] == "Total duration":
        volume["duration"] = answers.duration(f"{prefix}.duration", "hours", "minutes")
    return volume


def read_music(answers, project_type):
    """Sans activité nommée, les questions communes sont dans activities.0."""
    first = "music.activities.0"
    if project_type == "Single track":
        music = {"track_count": 1,
                 "duration_preference": answers.choice("music.duration_preference",
                                                       brief.DURATION_PREFERENCES)}
        if music["duration_preference"] == "Specific duration":
            music["duration"] = answers.duration("music.duration", "minutes", "seconds")
        return {**music, **read_details(answers, first)}
    if project_type != "Multiple tracks":
        return read_details(answers, first)

    raw_activities = answers.get("music.activities")
    count = len(raw_activities) if isinstance(raw_activities, list) else 0
    activities = []
    for index in range(max(count, 1)):
        prefix = f"music.activities.{index}"
        activities.append({"name": answers.text(f"{prefix}.name"),
                           **read_details(answers, prefix)})
    if len(activities) == 1:
        scope = "Overall volume"  # MUS-10
    else:
        scope = answers.choice("music.volume_scope", brief.VOLUME_SCOPES)
    music = {"activities": activities, "volume_scope": scope}
    if scope == "Overall volume":
        music["overall_volume"] = read_volume(answers, "music.overall_volume")
    elif scope == "Volume per activity":
        for index, activity in enumerate(activities):
            activity["volume"] = read_volume(answers,
                                             f"music.activities.{index}.volume")
    return music


# --- Étape 3 (MUS-15 à MUS-25) ---


def read_usage(answers, project_type):
    usage = {"uses": answers.choices("usage.uses", brief.USES)}
    uses = usage["uses"]
    if "Physical venues" in uses:
        usage["number_of_locations"] = answers.integer("usage.number_of_locations", 1)
    if "Digital content" in uses:
        usage["digital_platforms"] = answers.choices("usage.digital_platforms",
                                                     brief.DIGITAL_PLATFORMS)
        usage["monetised"] = answers.choice("usage.monetised", brief.YES_NO)
    if "Advertising" in uses:
        usage["advertising_channels"] = answers.choices("usage.advertising_channels",
                                                        brief.ADVERTISING_CHANNELS)
    if "Events" in uses:
        usage["event_type"] = answers.choice("usage.event_type", brief.EVENT_TYPES)
        usage["event_frequency"] = answers.choice("usage.event_frequency",
                                                  brief.EVENT_FREQUENCIES)
    usage["additional_usage_info"] = answers.text("usage.additional_usage_info",
                                                  optional=True)
    usage["licence_duration"] = answers.choice("usage.licence_duration",
                                               brief.LICENCE_DURATIONS)
    if usage["licence_duration"] == "Custom duration":
        usage["custom_duration"] = answers.text("usage.custom_duration")
    usage["exclusivity"] = answers.choice("usage.exclusivity",
                                          brief.EXCLUSIVITY_CHOICES)
    usage["service_type"] = answers.choice("usage.service_type", brief.SERVICE_TYPES)
    if usage["service_type"] == brief.RECURRING:
        usage["delivery_frequency"] = answers.choice("usage.delivery_frequency",
                                                     brief.DELIVERY_FREQUENCIES)
        if usage["delivery_frequency"] == "Other":
            usage["frequency_details"] = answers.text("usage.frequency_details")
        if project_type == "Multiple tracks":
            usage["library_evolution"] = answers.choice(
                "usage.library_evolution", brief.LIBRARY_EVOLUTIONS, optional=True)
    return usage


# --- Étapes 4 et 5 (MUS-26 à MUS-28) ---


def read_delivery(answers, service_type):
    delivery = {"has_deadline": answers.choice("delivery.has_deadline",
                                               brief.DEADLINE_CHOICES),
                "budget": None}
    if delivery["has_deadline"] == "Yes":
        delivery["deadline"] = answers.text("delivery.deadline")

    amount = answers.text("delivery.amount", optional=True)
    if amount is None:
        return delivery
    budget = {"amount": None,
              "currency": answers.choice("delivery.currency", brief.CURRENCIES)}
    try:
        budget["amount"] = brief.parse_amount(amount)
        if budget["amount"] > MAX_NUMBER:
            answers.fail("delivery.amount", "This number is too large.")
    except ValueError as error:
        answers.fail("delivery.amount", str(error))
    if budget["currency"] == "Other":
        budget["other_currency"] = answers.text("delivery.other_currency")
    if service_type == brief.RECURRING:
        budget["scope"] = answers.choice("delivery.budget_scope", brief.BUDGET_SCOPES)
    delivery["budget"] = budget
    return delivery


def read_contact(answers):
    contact = {
        "full_name": answers.text("contact.full_name"),
        "email": answers.text("contact.email"),
        "company": answers.text("contact.company", optional=True),
        "additional_info": answers.text("contact.additional_info", optional=True),
    }
    if contact["email"] is not None:
        # split() repère aussi les tabulations et retours à la ligne.
        email = contact["email"]
        error = brief.email_error(email if email.split() == [email] else " ")
        if error:
            answers.fail("contact.email", error)
    return contact
