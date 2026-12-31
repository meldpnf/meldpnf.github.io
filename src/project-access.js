// Les accès au questionnaire existent en local (npm run dev) et sur Render,
// où VITE_PROJECT_FORM=on (voir render.yaml).
// Sur GitHub Pages, ils restent masqués : aucun serveur n'y enregistre les demandes.
export const projectFormEnabled = import.meta.env.DEV || import.meta.env.VITE_PROJECT_FORM === 'on'
