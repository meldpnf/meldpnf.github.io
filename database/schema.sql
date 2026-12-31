PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS clients (
    client_id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL,
    organization TEXT
);

-- Une adresse e-mail = un seul client, sans tenir compte des majuscules
-- ni des espaces au debut et a la fin.
CREATE UNIQUE INDEX IF NOT EXISTS clients_email_unique
    ON clients (lower(trim(email)));

CREATE TABLE IF NOT EXISTS requests (
    request_id INTEGER PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(client_id),
    category TEXT NOT NULL
        CHECK (category IN ('Music', 'Visuals', 'Social', 'Dev', 'QA')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'New request'
        CHECK (status IN ('New request', 'Under review', 'In discussion', 'Quote sent', 'Accepted', 'Declined')),
    is_read INTEGER NOT NULL DEFAULT 0
        CHECK (is_read IN (0, 1))
);

CREATE TABLE IF NOT EXISTS music_requests (
    request_id INTEGER PRIMARY KEY REFERENCES requests(request_id),
    project_description TEXT NOT NULL,
    project_type TEXT NOT NULL
        CHECK (project_type IN('Single track', 'Multiple tracks', 'Not sure yet')),
    volume_scope TEXT
        CHECK (volume_scope IN('Overall volume', 'Volume per activity')),
    volume_type TEXT
        CHECK (volume_type IN('Number of tracks', 'Total duration', 'Not sure yet')),
    track_count INTEGER 
        CHECK (track_count BETWEEN 1 AND 999),
    duration_seconds INTEGER 
        CHECK (duration_seconds > 0),
    duration_preference TEXT
        CHECK (duration_preference IN('Specific duration', 'No preference', 'Not sure yet')),
    licence_duration TEXT NOT NULL
        CHECK (licence_duration IN ('One-time use', '1 month', '3 months', '6 months', '1 year', 'Unlimited duration', 'Custom duration', 'To be discussed')),
    licence_duration_details TEXT,
    exclusivity TEXT NOT NULL
        CHECK (exclusivity IN ('Yes', 'No', 'To be discussed')),
    service_type TEXT NOT NULL
        CHECK (service_type IN ('One-time delivery', 'Recurring deliveries', 'To be discussed')),
    delivery_frequency TEXT
        CHECK (delivery_frequency IN ('Weekly', 'Monthly', 'Every 3 months', 'Other', 'To be discussed')),
    delivery_frequency_details TEXT,
    library_evolution TEXT
        CHECK (library_evolution IN ('Expand my existing library', 'Replace my entire library', 'To be discussed')),
    delivery_deadline TEXT,
    budget_amount REAL
        CHECK (budget_amount > 0),
    budget_currency TEXT
        CHECK (budget_currency IN ('EUR', 'USD', 'GBP', 'Other')),
    budget_scope TEXT
        CHECK (budget_scope IN ('Per delivery', 'Whole project')),
    additional_usage_information TEXT,
    additional_information TEXT,
    budget_currency_details TEXT
);

CREATE TABLE IF NOT EXISTS music_activities (
    activity_id INTEGER PRIMARY KEY,
    request_id INTEGER NOT NULL REFERENCES music_requests(request_id),
    activity_name TEXT,
    musical_style TEXT NOT NULL,
    musical_references TEXT,
    specific_requirements TEXT NOT NULL
        CHECK (specific_requirements IN ('Yes', 'No', 'Not sure yet')),
    requirements_details TEXT,
    volume_type TEXT
        CHECK (volume_type IN ('Number of tracks', 'Total duration', 'Not sure yet')),
    track_count INTEGER
        CHECK (track_count BETWEEN 1 AND 999),
    duration_seconds INTEGER
        CHECK (duration_seconds > 0)
);

CREATE TABLE IF NOT EXISTS music_usages (
    usage_id INTEGER PRIMARY KEY,
    request_id INTEGER NOT NULL REFERENCES music_requests(request_id),
    usage_type TEXT NOT NULL
        CHECK (usage_type IN ('Physical venues', 'Digital content', 'Advertising', 'Events', 'Personal use', 'Other')),
    location_count INTEGER
        CHECK (location_count > 0),
    is_monetised INTEGER
        CHECK (is_monetised IN (0, 1)),
    event_type TEXT
        CHECK (event_type IN ('Private event', 'Public event', 'Corporate event', 'Other')),
    event_frequency TEXT
        CHECK (event_frequency IN ('One-time', 'Recurring')),
    UNIQUE (request_id, usage_type)
);

CREATE TABLE IF NOT EXISTS music_usage_channels (
    usage_id INTEGER NOT NULL REFERENCES music_usages(usage_id),
    channel TEXT NOT NULL
        CHECK (channel IN ('Social media', 'Website', 'Videos / Streaming', 'Podcasts', 'Apps / Video games', 'Online advertising', 'Television', 'Radio', 'Cinema', 'Other')),
    PRIMARY KEY (usage_id, channel)
);