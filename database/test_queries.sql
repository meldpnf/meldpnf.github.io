-- Ancienne instruction desactivee : ne pas rejouer.
-- INSERT INTO clients (full_name, email)
-- VALUES ('Alice Martin', 'alice@example.com');

SELECT * FROM clients; 
SELECT * FROM requests;
SELECT * FROM music_requests;

SELECT * FROM clients
WHERE client_id = 2;

-- Ancienne instruction desactivee : ne pas rejouer.
-- DELETE FROM clients
-- WHERE client_id IN (2,3);

-- Ancienne instruction desactivee : ne pas rejouer.
-- UPDATE clients
-- SET organization = 'Studio Horizon'
-- WHERE client_id = 1;

-- Ancienne instruction desactivee : ne pas rejouer.
-- INSERT INTO requests (client_id, category)
-- VALUES (1, 'Music');

SELECT clients.full_name, music_requests.*
FROM music_requests
JOIN requests ON music_requests.request_id = requests.request_id
JOIN clients ON requests.client_id = clients.client_id
WHERE music_requests.request_id = 4;

SELECT * FROM music_activities WHERE request_id = 4;

SELECT * FROM music_usages WHERE request_id = 4;

SELECT * FROM music_usage_channels WHERE usage_id = 6;

SELECT * FROM clients WHERE client_id = 4;

SELECT budget_amount, budget_currency, budget_scope
FROM music_requests WHERE request_id = 3;

SELECT * FROM music_usage_channels WHERE usage_id = 5;

SELECT activity_name, track_count
FROM music_activities WHERE activity_id = 1;