import { resolve } from 'node:path'
import { defineConfig } from 'vite'

// Le site a plusieurs pages : on les liste pour que `npm run build` les inclue toutes
export default defineConfig({
  // Écoute sur toutes les adresses : localhost seul ne répondait pas sur cette machine
  server: {
    host: true,
    // Questionnaire : Vite transmet /api au serveur Python local (npm run api)
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
    // Fichiers que Vite ne doit jamais servir : ses valeurs par défaut + les bases SQLite et le code Python
    fs: {
      deny: ['.env', '.env.*', '*.{crt,pem}', '**/.git/**', '**/database/**', '**/*.db*', '**/scripts/**'],
    },
  },
  // /project/music/ est volontairement absente : le site en ligne n'a pas encore de serveur pour l'enregistrer
  build: {
    rollupOptions: {
      input: {
        main: resolve(import.meta.dirname, 'index.html'),
        dev: resolve(import.meta.dirname, 'dev/index.html'),
        qa: resolve(import.meta.dirname, 'qa/index.html'),
        visuals: resolve(import.meta.dirname, 'visuals/index.html'),
        music: resolve(import.meta.dirname, 'music/index.html'),
        socialMeily: resolve(import.meta.dirname, 'social/meily/index.html'),
        socialCathy: resolve(import.meta.dirname, 'social/cathy/index.html'),
        contact: resolve(import.meta.dirname, 'contact/index.html'),
      },
    },
  },
})
