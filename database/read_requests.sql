-- Lire toutes les demandes MUSIC, sans rien modifier.
-- A lancer sur une copie de la base de production (npm run requests).
-- Une demande se retrouve dans les trois resultats grace a request_id.

-- 1. Client, projet, licence, livraison et budget : une ligne par demande
SELECT
    requests.request_id,
    requests.created_at,
    requests.category,
    requests.status,
    requests.is_read,
    clients.client_id,
    clients.full_name,
    clients.email,
    clients.organization,
    music_requests.project_description,
    music_requests.project_type,
    music_requests.volume_scope,
    music_requests.volume_type,
    music_requests.track_count,
    music_requests.duration_seconds,
    music_requests.duration_preference,
    music_requests.licence_duration,
    music_requests.licence_duration_details,
    music_requests.exclusivity,
    music_requests.service_type,
    music_requests.delivery_frequency,
    music_requests.delivery_frequency_details,
    music_requests.library_evolution,
    music_requests.delivery_deadline,
    music_requests.budget_amount,
    music_requests.budget_currency,
    music_requests.budget_currency_details,
    music_requests.budget_scope,
    music_requests.additional_usage_information,
    music_requests.additional_information
FROM requests
JOIN clients ON clients.client_id = requests.client_id
JOIN music_requests ON music_requests.request_id = requests.request_id
ORDER BY requests.request_id DESC;

-- 2. Activites : une ligne par activite
SELECT
    request_id,
    activity_id,
    activity_name,
    musical_style,
    musical_references,
    specific_requirements,
    requirements_details,
    volume_type,
    track_count,
    duration_seconds
FROM music_activities
ORDER BY request_id DESC, activity_id;

-- 3. Usages : une ligne par usage, avec tous ses canaux
SELECT
    music_usages.request_id,
    music_usages.usage_id,
    music_usages.usage_type,
    music_usages.location_count,
    music_usages.is_monetised,
    music_usages.event_type,
    music_usages.event_frequency,
    group_concat(music_usage_channels.channel, ', ') AS channels
FROM music_usages
LEFT JOIN music_usage_channels ON music_usage_channels.usage_id = music_usages.usage_id
GROUP BY music_usages.usage_id
ORDER BY music_usages.request_id DESC, music_usages.usage_id;
