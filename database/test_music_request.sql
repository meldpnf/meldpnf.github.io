-- Scenario 1 - Alice Martin : Multiple tracks
-- Base : meily-lab-test.db uniquement.
-- Executer TOUT le fichier : Ctrl+Shift+Q, sans rien selectionner.
-- Deja enregistre ? Erreur UNIQUE attendue, aucun doublon cree.

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

INSERT INTO clients (client_id, full_name, email, organization)
VALUES (1, 'Alice Martin', 'alice@example.com', 'Studio Horizon');

INSERT INTO requests (request_id, client_id, category)
VALUES (1, 1, 'Music');

INSERT INTO music_requests (
    request_id, project_description, project_type,
    volume_scope, licence_duration, exclusivity,
    service_type, delivery_frequency, library_evolution,
    delivery_deadline, budget_amount, budget_currency, budget_scope
)
VALUES (
    1, 'Music library for Studio Horizon', 'Multiple tracks',
    'Volume per activity', '1 year', 'No',
    'Recurring deliveries', 'Monthly', 'Expand my existing library',
    'Around March', 300, 'EUR', 'Per delivery'
);

INSERT INTO music_activities (
    request_id, activity_name, musical_style,
    specific_requirements, volume_type, track_count, duration_seconds
)
VALUES
    (1, 'Pilates', 'Ambient', 'No', 'Number of tracks', 10, NULL),
    (1, 'Cardio', 'Electronic', 'No', 'Total duration', NULL, 7200);

INSERT INTO music_usages (
    usage_id, request_id, usage_type, location_count, is_monetised
)
VALUES
    (1, 1, 'Physical venues', 1, NULL),
    (2, 1, 'Digital content', NULL, 1);

INSERT INTO music_usage_channels (usage_id, channel)
VALUES
    (2, 'Social media'),
    (2, 'Website');

COMMIT;

-- Controle : base utilisee + demande enregistree (1 ligne attendue)
SELECT
    (SELECT file FROM pragma_database_list WHERE name = 'main') AS base,
    clients.full_name, music_requests.project_type
FROM music_requests
JOIN requests ON music_requests.request_id = requests.request_id
JOIN clients ON requests.client_id = clients.client_id
WHERE music_requests.request_id = 1;

-- Scenario 2 - Paul Dupont : Single track
-- Base : meily-lab-test.db uniquement.
-- Executer TOUT le fichier : Ctrl+Shift+Q, sans rien selectionner.
-- Deja enregistre ? Erreur UNIQUE attendue, aucun doublon cree.

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

INSERT INTO clients (client_id, full_name, email)
VALUES (2, 'Paul Dupont', 'paul@example.com');

INSERT INTO requests (request_id, client_id, category)
VALUES (2, 2, 'Music');

INSERT INTO music_requests (
    request_id, project_description, project_type,
    track_count, duration_seconds, duration_preference,
    licence_duration, exclusivity, service_type
)
VALUES (
    2, 'Personal music project', 'Single track',
    1, 222, 'Specific duration',
    'One-time use', 'No', 'One-time delivery'
);

INSERT INTO music_activities (
    request_id, musical_style, specific_requirements
)
VALUES (2, 'Cinematic', 'No');

INSERT INTO music_usages (request_id, usage_type)
VALUES (2, 'Personal use');

COMMIT;

-- Controle : base utilisee + demande enregistree (1 ligne attendue)
SELECT
    (SELECT file FROM pragma_database_list WHERE name = 'main') AS base,
    clients.full_name, music_requests.project_type
FROM music_requests
JOIN requests ON music_requests.request_id = requests.request_id
JOIN clients ON requests.client_id = clients.client_id
WHERE music_requests.request_id = 2;

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

INSERT INTO clients (client_id, full_name, email, organization)
VALUES (3, 'Clara Bernard', 'clara@example.com', 'Studio Nova');

INSERT INTO requests (request_id, client_id, category)
VALUES (3, 3, 'Music');

INSERT INTO music_requests (
    request_id, project_description, project_type,
    licence_duration, licence_duration_details,
    exclusivity, service_type
)
VALUES (
    3, 'Music for Studio Nova', 'Not sure yet',
    'Custom duration', '18 months',
    'To be discussed', 'To be discussed'
);

INSERT INTO music_activities (
    request_id, musical_style, specific_requirements,
    requirements_details
)
VALUES (3, 'Atmospheric electronic', 'Yes', 'Instrumental only');

INSERT INTO music_usages (usage_id, request_id, usage_type)
VALUES (4, 3, 'Advertising');

INSERT INTO music_usages (
    usage_id, request_id, usage_type, event_type, event_frequency
)
VALUES (5, 3, 'Events', 'Corporate event', 'One-time');

INSERT INTO music_usage_channels (usage_id, channel)
VALUES (4, 'Online advertising');

COMMIT;

-- TEST 04 - David Moreau

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

INSERT INTO clients (client_id, full_name, email, organization)
VALUES (4, 'David Moreau', 'david@example.com', 'Studio Atlas');

INSERT INTO requests (request_id, client_id, category)
VALUES (4, 4, 'Music');

INSERT INTO music_requests (
    request_id, project_description, project_type,
    volume_scope, volume_type, duration_seconds,
    licence_duration, exclusivity, service_type,
    delivery_frequency, library_evolution,
    budget_amount, budget_currency, budget_scope
)
VALUES (
    4, 'Music library for Studio Atlas', 'Multiple tracks',
    'Overall volume', 'Total duration', 10800,
    '6 months', 'Yes', 'Recurring deliveries',
    'Every 3 months', 'Replace my entire library',
    450, 'EUR', 'Whole project'
);

INSERT INTO music_activities (
    request_id, activity_name, musical_style, specific_requirements
)
VALUES
    (4, 'Relaxation', 'Ambient', 'No'),
    (4, 'Meditation', 'Acoustic', 'Not sure yet');

INSERT INTO music_usages (
    usage_id, request_id, usage_type, is_monetised
)
VALUES (6, 4, 'Digital content', 0);

INSERT INTO music_usage_channels (usage_id, channel)
VALUES (6, 'Podcasts');

COMMIT;