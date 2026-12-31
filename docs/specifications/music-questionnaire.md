# Meily Lab — Cahier des charges fonctionnel du questionnaire MUSIC

**Version 0.3 · 31 décembre 2026 · Connexion Python / SQLite et décisions associées**  
Version 0.2 · 29 décembre 2026 · Mise à jour après la conception du schéma SQLite  
Version 0.1 · 17 décembre 2026 · Pour relecture avant développement  
Document en français · Interface en anglais · Maquette de référence : `Meily-Music.html`  
Emplacement prévu : `docs/specifications/music-questionnaire.md`

## 1. Objectif et périmètre

Permettre à une personne de décrire un projet musical en quelques minutes, même si elle ignore encore le volume souhaité. Mélina doit pouvoir relire la demande, identifier les précisions manquantes et préparer manuellement un devis. Le questionnaire ne calcule aucun prix et ne vaut ni commande ni acceptation d’une licence.

| Livraison | Fonctionnement attendu |
| --- | --- |
| Version Python (terminal) | Réalisée le 17 décembre 2026 dans `scripts/python/brief_projet.py`. Connectée à la base SQLite le 31 décembre 2026 (`scripts/python/music_storage.py`). |
| Étape SQL | Schéma conçu les 28 et 29 décembre 2026 : `database/schema.sql`, base locale `database/meily-lab.db` (voir section 8 bis). Campagne manuelle initiale terminée et automatisée le 31 décembre 2026 (voir `docs/qa/music-database-test-campaign.md`). Gestion des devis à étudier ensuite. |
| Interface web | Version locale réalisée le 31 décembre 2026 : page `/project/music/`, accessible depuis MUSIC et CONTACT (voir section 8 ter). Pas encore en ligne. |

Les identifiants MUS permettent de retrouver une règle dans le code ou de la relier plus tard à un cas de test. Les questions ouvertes de la section 9 restent à arbitrer.

## 2. Accès et introduction

- **MUS-01 — Accès.** Depuis MUSIC, ouvrir directement le questionnaire musical. Depuis CONTACT, conserver le choix entre un message libre et une demande de projet. Dans ce second parcours, choisir Music, Visuals, Social, Dev ou QA. Les deux accès à Music conduisent au même questionnaire, sans redemander la catégorie. Seul le parcours musical est couvert ici.
- **MUS-02 — Navigation.** Regrouper les questions en cinq étapes. Afficher les précisions conditionnelles dans l’étape en cours. Autoriser les retours et la correction avant confirmation. Sur le Web, proposer des choix cliquables. Dans le terminal, présenter les options disponibles sans demander de mémoriser leur orthographe.
- **MUS-03 — Information préalable.** Avant la première étape, présenter la démarche, puis proposer **Start my project**. La consultation de **Learn more about music licensing** est facultative.

### Texte d’introduction proposé pour relecture

> I direct each project using AI tools such as Suno, then select, edit and refine the music myself.
>
> Commercial use depends on the agreed licence. Copyright protection and absolute uniqueness cannot be guaranteed. Public playback may involve additional royalties or licensing fees.
>
> Your answers will help me prepare a personalised quote. No payment or commitment is required.

### Contenu du lien d’information

Cinq rubriques dépliables dans la version web, consultables à la demande dans le terminal.

| Rubrique | Informations à présenter |
| --- | --- |
| Creative process | Rôle de Mélina dans la direction artistique, la sélection, le montage et la finition audio. Utilisation de Suno et du forfait applicable au projet. |
| Commercial use | Usages à préciser dans le devis en fonction des droits effectivement disponibles. Renvoyer aux [conditions de Suno](https://suno.com/terms). |
| Copyright & exclusivity | Distinguer l’engagement de Mélina de ne pas proposer le même enregistrement à d’autres clients et l’impossibilité de garantir son unicité absolue. |
| Public performance & royalties | Signaler les éventuelles autorisations ou redevances de diffusion publique selon le pays et l’usage. Ne promettre aucune exonération. |
| Quotes & commitments | Rappeler que la demande est sans engagement. Les conditions définitives seront communiquées avant toute commande. |

Ces textes restent informatifs. Vérifier les conditions applicables avant commercialisation et indiquer la date réelle de cette vérification lors de la publication.

## 3. Étape 1 — Project

| Réf. | Question | Réponse |
| --- | --- | --- |
| MUS-04 | What is your project or business activity? | Description libre, sans secteur d’activité imposé. |
| MUS-05 | What kind of music project do you have in mind? | Un choix parmi Single track, Multiple tracks et Not sure yet. Une bibliothèque musicale relève de Multiple tracks. |

## 4. Étape 2 — Music requirements

**MUS-06 — Questions musicales communes.** Les poser une fois pour un morceau unique ou un projet indécis, et une fois par activité pour plusieurs morceaux.

| Question | Réponse |
| --- | --- |
| Musical style & atmosphere | Texte libre |
| Musical references (optional) | Texte libre facultatif |
| Do you have any specific musical or technical requirements? | Yes / No / Not sure yet |
| Please describe your requirements | Texte libre affiché uniquement après Yes. Aucune question technique supplémentaire. |

### Parcours selon le type de projet

- **MUS-07 — Single track.** Fixer le nombre de morceaux à 1. Demander *Do you have a duration in mind?* avec Specific duration / No preference / Not sure yet. Seul Specific duration ouvre Minutes et Seconds. Poser ensuite les questions MUS-06.
- **MUS-08 — Not sure yet.** Poser uniquement MUS-06. Passer à l’étape 3 sans demander de durée, de quantité ni d’activité supplémentaire.
- **MUS-09 — Multiple tracks.** Commencer par une activité. Demander *Activity or context (e.g. relaxation, restaurant ambience, boxing classes, TikTok videos)*, puis MUS-06. Permettre d’ajouter autant d’activités que nécessaire avec *Add another activity* ou d’en retirer avec *Remove activity*, en conservant au moins une activité. Chaque activité garde ses propres réponses.

### Volume des projets Multiple tracks

| Réf. | Situation | Comportement |
| --- | --- | --- |
| MUS-10 | Une seule activité | Appliquer Overall volume automatiquement. |
| MUS-11 | Au moins deux activités | Demander *How would you like to define the amount of music needed?* Proposer Overall volume / Volume per activity. Sur le Web, cette question est fusionnée avec MUS-14 (voir section 8 ter). |
| MUS-12 | Overall volume | Poser la question de volume une seule fois pour le projet. |
| MUS-13 | Volume per activity | Afficher le nom de chaque activité et poser la question pour chacune. Les unités peuvent différer d’une activité à l’autre. |

**MUS-14 — How much music do you need?**

- **Number of tracks** → Approximate number of tracks, de 1 à 999 (décision du 31 décembre).
- **Total duration** → Hours et Minutes.
- **Not sure yet** → aucune quantité à saisir. Conserver cette réponse sans la convertir en zéro.

## 5. Étape 3 — Usage & licensing

**MUS-15 — How will the music be used?** Plusieurs choix sont possibles. Cumuler les blocs correspondants sur la même page. Aucune question géographique dans le premier contact.

| Réf. | Usage sélectionné | Questions complémentaires |
| --- | --- | --- |
| MUS-16 | Physical venues | *Number of locations*. Nombre entier, minimum 1. |
| MUS-17 | Digital content | *Where will the music be used?* Choix multiples parmi Social media, Website, Videos / Streaming, Podcasts, Apps / Video games, Other. Puis *Will the content be monetised?* Yes / No. |
| MUS-18 | Advertising | *Where will the advertisement be broadcast?* Choix multiples parmi Social media, Online advertising, Television, Radio, Cinema, Other. |
| MUS-19 | Events | *What type of event is it?* Private event / Public event / Corporate event / Other. Puis *Is this a one-time or recurring event?* One-time / Recurring. |
| MUS-20 | Personal use ou Other | Aucun bloc dédié. Un champ *Additional usage information (optional)* est disponible pour tous les usages. |

### Conditions communes au projet entier

Les réponses suivantes s’appliquent à toutes les activités. La durée d’utilisation, la fréquence d’un événement et celle des livraisons sont trois informations indépendantes.

| Réf. | Question | Réponses et conditions |
| --- | --- | --- |
| MUS-21 | How long do you intend to use the music? | One-time use / 1 month / 3 months / 6 months / 1 year / Unlimited duration / Custom duration / To be discussed. Si Custom duration, afficher *Please specify the duration*. |
| MUS-22 | Would you like the music to be reserved exclusively for your project? | Yes / No / To be discussed. Si elle est convenue, l’exclusivité couvre la durée de la licence. |
| MUS-23 | What type of service are you looking for? | One-time delivery / Recurring deliveries / To be discussed. |
| MUS-24 | How often would you like to receive new music? | Uniquement pour Recurring deliveries. Weekly / Monthly / Every 3 months / Other / To be discussed. Si Other, afficher *Please specify the frequency*. |
| MUS-25 | How would you like your music library to evolve? (optional) | Uniquement pour **Multiple tracks ET Recurring deliveries**. Expand my existing library / Replace my entire library / To be discussed. La personne peut aussi laisser la question sans réponse. |

Texte d’aide de MUS-22 : *If we agree on exclusivity, I won’t offer or license the same recording to other clients during your licence.*

## 6. Étape 4 — Delivery & budget

- **MUS-26 — Delivery deadline (optional).** *Modifié le 28-29 décembre 2026.* La personne peut indiquer une échéance précise ou approximative en texte libre, par exemple « 15 March 2027 », « Around March » ou « Within 3 months ». Aucune date exacte n’est imposée. L’absence de réponse est acceptée et signifie qu’aucune échéance n’est indiquée. Pour des livraisons récurrentes, l’échéance concerne la première livraison (décision du 17 décembre). Stockage : colonne `delivery_deadline` (TEXT, facultative). Le programme demande d’abord *Do you have a delivery deadline?* (Yes / No, I'm flexible), puis le texte libre uniquement après Yes. *No, I'm flexible* est enregistré comme NULL (décision du 31 décembre).
- **MUS-27 — Do you have a budget in mind? (optional)** Montant numérique libre accompagné de sa devise (EUR par défaut, USD, GBP ou Other). Aucune fourchette imposée. L’absence de budget est acceptée. Si Other, préciser la devise, stockée dans `budget_currency_details` (décision du 31 décembre). Pour des livraisons récurrentes, demander si le budget s’applique à chaque livraison (Per delivery) ou à toute la prestation (Whole project) (décision du 17 décembre).

## 7. Étape 5 — Contact & review

- **MUS-28 — Coordonnées.** Full name, Email address, Company / Organisation (optional), Additional information (optional). Aucun téléphone ni adresse postale. **Reconnaissance du client (décision du 31 décembre) :** rechercher l’adresse e-mail normalisée (sans espaces superflus ni distinction de majuscules). Si elle existe, rattacher la demande à ce client, sans modifier sa fiche. Sinon, créer une nouvelle fiche. L’index unique `clients_email_unique` empêche les doublons dans SQLite. Cette reconnaissance sert uniquement au classement interne : elle n’authentifie pas la personne et ne donne jamais accès à ses anciennes demandes.
- **MUS-29 — Récapitulatif.** Afficher *Project summary* organisé par étape, avec chaque activité, ses propres réponses et le volume applicable. Permettre de modifier chaque étape avec *Edit*, puis de revoir la demande actualisée.
- **MUS-30 — Confirmation.** Texte prévu : *Submitting this request does not commit you to any purchase.* Le futur bouton web *Submit my request* ne doit annoncer un envoi réussi qu’après transmission réelle. Dans la version Python locale, la demande est enregistrée après la confirmation, en une seule transaction : tout est enregistré, ou rien. Indiquer clairement que rien n’a été envoyé en ligne. En cas d’échec, conserver les réponses et permettre de réessayer.

## 8. Cohérence des données et préparation de la QA

Les points suivants sont des **critères de cohérence proposés pour relecture**. Ils ne constituent pas une campagne de tests exécutée.

| Réf. | Comportement à vérifier |
| --- | --- |
| MUS-31 | Une correction conserve les réponses encore pertinentes. Les réponses aux questions devenues inapplicables sont exclues du récapitulatif et de la demande finale. |
| MUS-32 | Chaque volume reste associé à la bonne activité, même après suppression d’une autre activité. Le passage à une seule activité rétablit le volume global. Ne pas additionner automatiquement des morceaux et des durées. |
| MUS-33 | Distinguer une réponse indécise, un champ facultatif vide et une question inapplicable. Conserver les unités et la devise avec leurs valeurs. |
| MUS-34 | En cas de saisie invalide, expliquer quoi corriger et permettre une nouvelle saisie sans perdre les étapes précédentes. |

Pour assurer la traçabilité, les futurs cas de test pourront citer les références MUS concernées. Mélina rédigera ses cas et consignera ses observations. Le journal `docs/learning-log.md` distinguera conception, code produit par l’IA et vérifications effectivement réalisées par chacune des parties.

## 8 bis. Stockage SQLite

Schéma de référence : `database/schema.sql`. Six tables. Colonne `budget_currency_details` ajoutée à `music_requests` le 31 décembre 2026.

| Table | Contenu | Relation |
| --- | --- | --- |
| `clients` | Full name, Email address, Company / Organisation (MUS-28). | Commune à toutes les catégories. |
| `requests` | Catégorie (Music, Visuals, Social, Dev, QA), date de réception, statut de traitement, état de lecture. | Commune. Une demande appartient à un client (1 à N). |
| `music_requests` | Description et type de projet, volume global, licence, exclusivité, livraisons, échéance, budget, informations complémentaires. | 1 à 1 avec `requests`. |
| `music_activities` | Style, références, exigences et volume propre à chaque activité. | 1 à N avec `music_requests`. |
| `music_usages` | Un usage sélectionné (MUS-15) et ses précisions : nombre de lieux, monétisation, type et fréquence d’événement. | 1 à N avec `music_requests`. Un même usage une seule fois par demande. |
| `music_usage_channels` | Supports numériques (MUS-17) et canaux publicitaires (MUS-18). | 1 à N avec `music_usages`. |

Règles de stockage validées :

- Les différentes activités d’un même projet restent rattachées à une seule demande. Les droits d’utilisation et les conditions générales (MUS-21 à MUS-27) concernent l’ensemble du projet et sont stockés dans `music_requests`.
- **Statut de traitement** (`requests.status`) : New request (par défaut), Under review, In discussion, Quote sent, Accepted, Declined.
- **État de lecture** (`requests.is_read`) : 0 = non lue (par défaut), 1 = lue. Indépendant du statut.
- **Date de réception** (`requests.created_at`) : remplie automatiquement par SQLite. Le format d’affichage est distinct du format de stockage.
- **Durées** : stockées en secondes (`duration_seconds`). La personne saisit des minutes et secondes, ou des heures et minutes. Le programme convertit dans les deux sens.
- **Oui / Non** (`is_monetised`) : stocké 1 / 0.
- **Réponse facultative non donnée ou question inapplicable** : NULL en SQL (None en Python).
- **Échéance** (`delivery_deadline`) : texte libre facultatif (voir MUS-26).

## 8 ter. Interface web locale

| Élément | Rôle |
| --- | --- |
| `project/music/index.html`, `src/project-music.js`, `src/project.css` | Affichage, questions conditionnelles, navigation entre les étapes. |
| `scripts/python/web_server.py` | Serveur local : options et textes, vérification, enregistrement. Flask depuis la préparation de Render. |
| `scripts/python/music_validation.py` | Validation côté serveur, avec les options et règles de `brief_projet.py`. |
| `scripts/python/music_storage.py` | Enregistrement SQLite, partagé avec la version terminal. |
| `src/project-access.js` | Active les accès au questionnaire en local et sur Render. |
| `scripts/python/notification.py` | En ligne : alerte e-mail sans donnée personnelle après l’enregistrement. |
| `scripts/python/download_requests.py`, `database/read_requests.sql` | Copie privée de la base de production et lecture de toutes les réponses. |

- **Lancement :** `npm run api` dans un terminal, `npm run dev` dans un autre. Vite transmet les adresses `/api` au serveur Python.
- **Base de développement :** `database/meily-lab-dev.db`, créée automatiquement et ignorée par Git. La base principale n’est pas utilisée.
- **Confidentialité :** aucune adresse ne permet de lire les demandes ou les clients. Vite refuse de servir les dossiers `database` et `scripts`.
- **En ligne :** GitHub Pages ne peut pas exécuter Python ni SQLite : les accès et la page y restent absents. La configuration pour Render est préparée mais pas encore déployée (voir [docs/deployment-render.md](../deployment-render.md)). Elle active le questionnaire avec `VITE_PROJECT_FORM=on` et limite le nombre d’envois. Les règles métier et la base sont inchangées.
- **Étape Music requirements :** la description saisie à l’étape Project est rappelée en lecture seule sous *Your project*. Pour Multiple tracks, l’encadré Volume précède les activités. Une seule question, *How much music do you need?*, propose Total number of tracks / Total duration / Different amounts per activity / Not sure yet. Les trois réponses globales sont enregistrées comme Overall volume avec leur type, et Different amounts per activity comme Volume per activity. Ce dernier choix ajoute une deuxième activité si nécessaire, retirée si elle est encore vide lors du retour à un volume global. Le volume par activité se remplit alors dans chaque encadré Activity, après les questions MUS-06. Passer du volume global au volume par activité, ou l’inverse, efface l’ancien volume, qui est redemandé.
- **Navigation :** Back à gauche, Next à droite. Pendant une modification depuis le récapitulatif : Cancel à gauche, Save changes à droite.
- **Choix d’interface :** pour une durée, une case laissée vide vaut 0. Le total doit rester supérieur à 0.

## 9. Décisions restant à prendre

| Sujet | Question à trancher avant de fixer la règle |
| --- | --- |
| Exclusivité pour un usage unique | Comment délimiter l’engagement si aucune période n’est encore fixée ? À préciser au devis. |

Décisions du 17 décembre déjà appliquées dans le programme Python : portée du budget pour les livraisons récurrentes (MUS-27), échéance = première livraison (MUS-26), nouvelle saisie du volume au retour au volume global, durées de plus de 59 minutes acceptées, EUR comme devise par défaut.

Décisions du 31 décembre 2026, prises par Mélina et appliquées : 999 morceaux au maximum (MUS-14), échéance Yes / No puis texte libre (MUS-26), colonne pour la devise Other (MUS-27), un seul client par adresse e-mail, réutilisé sans modification (MUS-28). Cette dernière règle remplace le choix initial, qui autorisait plusieurs clients avec la même adresse.

Le design final, l’envoi en ligne, la tarification automatique et la rédaction du contrat restent hors périmètre.
