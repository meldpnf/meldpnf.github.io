-- Tests des contraintes (TEST 05 a 15)
-- Base : meily-lab-test.db uniquement, avec les scenarios de test_music_request.sql.
-- Executer UN bloc a la fois (selectionner le bloc). Ne pas executer tout le fichier :
-- l'extension s'arrete a la premiere erreur, et ces tests provoquent des erreurs.
-- Apres un rejet, executer le SELECT de controle separement.

-- TEST 05 - NOT NULL : nom du client absent (rejet attendu)

INSERT INTO clients (client_id, email)
VALUES (999, 'test@example.com');

-- Controle : aucune ligne
SELECT * FROM clients WHERE client_id = 999;

-- TEST 06 - CHECK : categorie invalide (rejet attendu)

INSERT INTO requests (request_id, client_id, category)
VALUES (999, 1, 'Photography');

-- Controle : aucune ligne
SELECT * FROM requests WHERE request_id = 999;

-- TESTS 07 a 12 - Valeurs limites de track_count (activite Pilates d'Alice)
-- Regle du schema : de 1 a 999.
-- ROLLBACK annule la modification : la valeur d'Alice n'est pas changee.

-- TEST 07 - 0 (rejet attendu)
BEGIN TRANSACTION;
UPDATE music_activities SET track_count = 0 WHERE activity_id = 1;
SELECT activity_name, track_count FROM music_activities WHERE activity_id = 1;
ROLLBACK;

-- TEST 08 - 1 (accepte attendu)
BEGIN TRANSACTION;
UPDATE music_activities SET track_count = 1 WHERE activity_id = 1;
SELECT activity_name, track_count FROM music_activities WHERE activity_id = 1;
ROLLBACK;

-- TEST 09 - 2 (accepte attendu)
BEGIN TRANSACTION;
UPDATE music_activities SET track_count = 2 WHERE activity_id = 1;
SELECT activity_name, track_count FROM music_activities WHERE activity_id = 1;
ROLLBACK;

-- TEST 10 - 998 (accepte attendu)
BEGIN TRANSACTION;
UPDATE music_activities SET track_count = 998 WHERE activity_id = 1;
SELECT activity_name, track_count FROM music_activities WHERE activity_id = 1;
ROLLBACK;

-- TEST 11 - 999 (accepte attendu)
BEGIN TRANSACTION;
UPDATE music_activities SET track_count = 999 WHERE activity_id = 1;
SELECT activity_name, track_count FROM music_activities WHERE activity_id = 1;
ROLLBACK;

-- TEST 12 - 1000 (rejet attendu)
BEGIN TRANSACTION;
UPDATE music_activities SET track_count = 1000 WHERE activity_id = 1;
SELECT activity_name, track_count FROM music_activities WHERE activity_id = 1;
ROLLBACK;

-- Controle apres les tests 07 a 12 : Pilates, 10
SELECT activity_name, track_count FROM music_activities WHERE activity_id = 1;

-- TEST 13 - UNIQUE : usage deja enregistre pour la demande 1 (rejet attendu)

INSERT INTO music_usages (request_id, usage_type)
VALUES (1, 'Digital content');

-- Controle : une seule ligne
SELECT * FROM music_usages WHERE request_id = 1 AND usage_type = 'Digital content';

-- TEST 14 - PRIMARY KEY : identifiant client deja utilise (rejet attendu)

INSERT INTO clients (client_id, full_name, email)
VALUES (1, 'Thomas Martin', 'thomas@example.com');

-- Controle : toujours Alice Martin
SELECT * FROM clients WHERE client_id = 1;

-- TEST 15 - FOREIGN KEY : client inexistant (rejet attendu)
-- Selectionner le PRAGMA et l'INSERT ensemble : sans PRAGMA, l'INSERT est accepte.

PRAGMA foreign_keys = ON;

INSERT INTO requests (request_id, client_id, category)
VALUES (1001, 999, 'Music');

-- Controle : aucune ligne
SELECT * FROM requests WHERE request_id = 1001;

UPDATE music_activities SET track_count = 10
WHERE activity_id = 1;

SELECT * FROM music_activities WHERE activity_id = 1;