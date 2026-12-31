// Les accès au questionnaire n'existent qu'en local (npm run dev).
// Le site en ligne n'a pas encore de serveur pour enregistrer les demandes :
// à activer au moment du déploiement de l'API.
export const projectFormEnabled = import.meta.env.DEV
