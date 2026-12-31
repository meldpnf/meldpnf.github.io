import './style.css'
import './music.css'
import { projectFormEnabled } from './project-access.js'
import { siApplemusic, siDeezer, siSpotify, siYoutubemusic } from 'simple-icons'
// Discographie générée par `npm run music` (voir scripts/fetch-music.js)
// Le lien de la piste est fourni pour les singles d’un seul morceau.
import discography from './data/discography.json'

// Pages artiste générales : à remplir avec les vraies adresses.
// Tant qu'une adresse est vide, le lien s'affiche grisé et n'est pas cliquable.
// `icon` = logo (forme + couleur officielle, venant de Simple Icons) ; All platforms n'en a pas.
const platforms = [
  { name: 'Spotify', url: 'https://open.spotify.com/intl-fr/artist/4dTGD91bsXIOudcBAI16EB', icon: siSpotify },
  { name: 'Apple Music', url: 'https://music.apple.com/us/artist/meily/1882207700', icon: siApplemusic },
  { name: 'YouTube Music', url: 'https://music.youtube.com/@bymeily', icon: siYoutubemusic },
  { name: 'Deezer', url: 'https://www.deezer.com/fr/artist/406601402', icon: siDeezer },
  { name: 'All platforms', url: '', icon: null },
]


const escapeHtml = (text) => text.replace(/[&<>"]/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[char])

// Petit logo dessiné en SVG, dans la couleur officielle de la marque
const logo = (icon) =>
  icon
    ? `<svg class="platform__logo" viewBox="0 0 24 24" fill="#${icon.hex}" aria-hidden="true"><path d="${icon.path}"/></svg>`
    : ''

const platformLink = (platform) => {
  const content = `${logo(platform.icon)}<span>${platform.name}</span>`
  return platform.url
    ? `<a class="platform" href="${platform.url}" target="_blank" rel="noopener noreferrer">${content}</a>`
    : `<span class="platform platform--disabled">${content}</span>`
}

const trackRow = (track) => {
  const title = escapeHtml(track.title)
  const singleTrack = track.type === 'single' && track.trackCount === 1 && track.trackUrl
  const url = singleTrack ? track.trackUrl : track.url
  const height = singleTrack ? 152 : 352

  return `
    <li class="track${track.video ? ' track--with-video' : ''}" data-track="${track.trackKey}">
      <div class="track__audio">
        ${track.releaseDate ? `<time class="track__date" datetime="${track.releaseDate}">${track.releaseDate}</time>` : ''}
        ${url ? `<div class="track__embed" data-spotify-url="${escapeHtml(url)}" data-title="${title}" data-height="${height}" style="--embed-height: ${height}px"></div>` : `<p>${title}</p>`}
      </div>
      ${track.video ? `<button class="track__video" type="button" data-video="${track.video}" aria-label="Watch the video of ${title}">
        <img src="https://i.ytimg.com/vi/${track.video}/hqdefault.jpg" alt="" loading="lazy" />
        <span class="track__play" aria-hidden="true">▶ Watch</span>
      </button>` : ''}
    </li>
  `
}

document.querySelector('#app').innerHTML = `
  <main class="music">
    <a class="back" href="/">← MÉLINA</a>

    <header class="music__header">
      <h1>MUSIC</h1>
      <p>Songs, sounds and music videos.</p>
      <nav class="platforms" aria-label="Artist pages">
        ${platforms.map(platformLink).join('')}
      </nav>
      ${projectFormEnabled ? '<a class="music__project" href="/project/music/">Discuss your music project</a>' : ''}
    </header>

    <section>
      <h2>RELEASES</h2>
      <ul class="tracks">
        ${discography.map(trackRow).join('')}
      </ul>
    </section>
  </main>

  <dialog class="player" aria-label="Video player">
    <button class="player__close" type="button" aria-label="Close the video">×</button>
    <iframe class="player__frame" title="Video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>
  </dialog>
`

const player = document.querySelector('.player')
const frame = player.querySelector('.player__frame')
let activeSpotify = null

const pauseSpotify = () => {
  const previous = activeSpotify
  activeSpotify = null
  previous?.pause()
}

const mountSpotify = (api, panel) => {
  const url = new URL(panel.dataset.spotifyUrl)
  url.searchParams.set('theme', '0')
  const container = document.createElement('div')
  panel.append(container)

  api.createController(container, { url: url.href, height: Number(panel.dataset.height) }, (controller) => {
    const iframe = panel.querySelector('iframe')
    if (iframe) iframe.title = `Spotify player — ${panel.dataset.title}`

    let isPlaying = false
    const onPlay = () => {
      isPlaying = true
      if (player.open) {
        controller.pause()
      } else if (activeSpotify !== controller) {
        pauseSpotify()
        activeSpotify = controller
      }
    }

    controller.addListener('playback_started', onPlay)
    controller.addListener('playback_update', ({ data }) => {
      if (data.isPaused) {
        isPlaying = false
        if (activeSpotify === controller) activeSpotify = null
      } else if (!data.isBuffering && !isPlaying) {
        onPlay()
      }
    })
  })
}

const embeds = document.querySelectorAll('[data-spotify-url]')
if (embeds.length) {
  window.onSpotifyIframeApiReady = (api) => {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(({ target, isIntersecting }) => {
        if (!isIntersecting) return
        observer.unobserve(target)
        mountSpotify(api, target)
      })
    }, { rootMargin: '240px' })

    embeds.forEach((embed) => observer.observe(embed))
  }

  const script = document.createElement('script')
  script.src = 'https://open.spotify.com/embed/iframe-api/v1'
  script.async = true
  script.addEventListener('error', () => {
    embeds.forEach((embed) => {
      const link = document.createElement('a')
      link.href = embed.dataset.spotifyUrl
      link.textContent = `Listen on Spotify — ${embed.dataset.title}`
      embed.append(link)
    })
  })
  document.head.append(script)
}

document.querySelectorAll('[data-video]').forEach((button) => {
  button.addEventListener('click', () => {
    pauseSpotify()
    frame.src = `https://www.youtube-nocookie.com/embed/${button.dataset.video}?autoplay=1`
    player.showModal()
  })
})

player.querySelector('.player__close').addEventListener('click', () => player.close())

// Clic à côté de la vidéo (sur le fond) = fermer
player.addEventListener('click', (event) => {
  if (event.target === player) player.close()
})

// À la fermeture (×, Échap ou clic à côté), on vide le lecteur pour couper le son
player.addEventListener('close', () => {
  frame.src = ''
})
