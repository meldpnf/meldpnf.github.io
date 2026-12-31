# Meily Lab sur Render

État au 31 décembre 2026 : configuration prête et testée en local. Code sur la branche `render-test`, service Render pas encore créé. GitHub Pages reste le site en ligne.

## Fonctionnement

Un seul service Render, décrit dans `render.yaml` :

1. **Construction :** installe Python et Node, récupère les contenus Instagram, Spotify et YouTube, puis construit le site (`dist`).
2. **Exécution :** Gunicorn (le programme qui fait tourner Flask en ligne) lance `scripts/python/web_server.py`, qui donne les pages et l'API du questionnaire.
3. **Stockage :** la base SQLite est sur un disque persistant, `/var/data/meily-lab.db`. Tout le reste est effacé à chaque déploiement.

| Environnement | Questionnaire | Base |
| --- | --- | --- |
| Local (`npm run api` + `npm run dev`) | Visible | `database/meily-lab-dev.db` |
| GitHub Pages | Masqué | Aucune |
| Render (`VITE_PROJECT_FORM=on`) | Visible | `/var/data/meily-lab.db` |

## Installation locale

Les bibliothèques Python sont dans `.venv`, ignoré par Git :

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm run test:python
```

Sur Ubuntu, la première commande demande le paquet `python3-venv`.

## Synchronisation des contenus

- À chaque construction, comme sur GitHub Pages. Si une API échoue, la construction s'arrête et la version en ligne reste en place.
- Chaque jour à 5 h 30 UTC, `.github/workflows/render-daily-sync.yml` demande une reconstruction à Render. Sans le secret GitHub `RENDER_DEPLOY_HOOK_URL`, il ne fait rien. GitHub ne lance les tâches planifiées que depuis la branche par défaut (`main`) : pendant les essais sur `render-test`, la relance quotidienne est donc inactive.

## Sécurité

- Aucune adresse ne permet de lire les clients ou les demandes. Seuls les fichiers de `dist` sont servis.
- Toutes les réponses sont revérifiées par le serveur. Taille maximale : 100 Ko.
- Limites par visiteur : 120 vérifications par minute, 10 demandes par heure. Limite totale : 60 demandes par heure.
- Les compteurs sont en mémoire : garder `--workers 1`. Ils repartent de zéro à chaque redémarrage.
- La limite par visiteur utilise `X-Forwarded-For`, qui peut être falsifié. La limite totale n'en dépend pas. À vérifier sur le vrai service.
- Le serveur refuse de démarrer si `MEILY_DATABASE` manque ou si le dossier du disque n'existe pas.
- Les clés API se saisissent dans Render, jamais dans le dépôt.

## Alerte e-mail

Après chaque demande enregistrée, le serveur envoie « Une nouvelle demande MUSIC a été enregistrée. » depuis une adresse Gmail dédiée. Aucune coordonnée ni réponse n'y figure.

- Trois réglages, à saisir dans Render : `NOTIFY_GMAIL_ADDRESS`, `NOTIFY_GMAIL_APP_PASSWORD`, `NOTIFY_TO`. S'il en manque un, l'alerte est désactivée et le journal le signale au démarrage.
- L'envoi se fait après l'enregistrement, à part. Un échec est noté dans le journal (`Notification not sent`), sans nouvel essai : consulter la base régulièrement.
- En local, aucune alerte n'est envoyée.

## Consulter les demandes

En attendant l'espace privé, une commande copie la base de production sur l'ordinateur :

```bash
npm run requests
```

1. La copie passe par SSH, avec une clé enregistrée dans le compte Render. Aucune adresse web ne donne accès à la base.
2. Elle est vérifiée, puis rangée dans `~/meily-lab-private/`, hors du projet, lisible par Mélina seulement et non modifiable.
3. Ouvrir le fichier avec l'extension SQLite de VS Code, puis lancer `database/read_requests.sql` : client et projet, activités, usages.

À préparer une fois : une clé SSH avec phrase secrète, sa partie publique (`.pub`) ajoutée dans Render, et `RENDER_SSH_ADDRESS` dans `.env`. À la première connexion, comparer l'empreinte affichée avec celle de Frankfurt dans la [documentation Render](https://render.com/docs/ssh).

Chaque copie contient des données personnelles : ne pas l'envoyer ni la partager, et supprimer les anciennes copies. Modifier une copie ne change rien en production.

## Tests automatisés

`npm run test:python`. Aucun test n'envoie d'e-mail, ne contacte Render ou n'ouvre une vraie base.

| Fichier | Vérifie |
| --- | --- |
| `test_online_server.py` | Pages, fichiers interdits, limites d'envoi, démarrage et disque |
| `test_notification.py` | Contenu de l'alerte, demande gardée si Gmail échoue ou tarde |
| `test_download_requests.py` | Copie complète et privée, copie abîmée refusée, toutes les réponses visibles |

Reste à tester sur le vrai Render : construction, synchronisation, Gmail, SSH, conservation après redéploiement.

## Limites du disque Render

- Formule payante obligatoire, une seule instance.
- Courte coupure à chaque déploiement, donc aussi à la reconstruction quotidienne.
- Copies automatiques toutes les 24 h, gardées 7 jours. Render déconseille de les utiliser pour restaurer une base de données : une sauvegarde dédiée reste à prévoir.

Source : [documentation Render](https://render.com/docs/disks).

## À décider avant d'ouvrir aux utilisateurs

- Alerte Gmail et `npm run requests` à valider sur le vrai service.
- Sauvegarde régulière de la base hors de Render : `npm run requests` en crée une, mais seulement à la main.
- Information sur les données personnelles (nom, e-mail) et durée de conservation.
