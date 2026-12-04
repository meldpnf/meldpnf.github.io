import './style.css'
import './visuals.css'
import instagramPosts from './data/instagram.json'
import collabs from './data/collabs.json'
import layout from './data/visuals-layout.json'
import mobileLayout from './data/visuals-layout-mobile.json'
import { placePosts } from './visuals-placement.js'

// Les collabs publiées par d'autres créateurs sont notées à la main : le token Instagram
// ne donne pas accès à leurs posts, et `npm run instagram` réécrit instagram.json
const posts = [...instagramPosts, ...collabs]

// Titre court : la première ligne de la caption
const getTitle = (post) => post.caption.split('\n')[0].trim()

// Le texte vient d'Instagram : on évite qu'il soit lu comme du HTML
const escapeHtml = (text) =>
  text.replace(/[&<>"]/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[char])

// Garde seulement les posts qui contiennent ce hashtag
const withHashtag = (hashtag) => posts.filter((post) => post.caption.toLowerCase().includes(hashtag))

// Une image du post, à sa taille d'origine
const slide = ({ src, width, height }, alt, className = '') =>
  `<img class="${className}" src="${src}" alt="${alt}" width="${width}" height="${height}" loading="lazy" />`

// Écart de format à partir duquel une slide n'est plus recadrée, mais montrée en entier
const MAX_RATIO_GAP = 0.02

// Vrai si le format de cette image est trop loin de celui de la cover
const differsFromCover = (image, cover) =>
  Math.abs(image.width / image.height - cover.width / cover.height) > MAX_RATIO_GAP

// Les images défilent dans le cadre, indépendamment de la barre sous la couverture.
const carousel = (post, title) => {
  const slides = post.images.map((image, index) =>
    slide(image, `${title}, image ${index + 1}`, differsFromCover(image, post.images[0]) ? 'slide--whole' : ''),
  )
  return `<div class="carousel__track">${slides.join('')}</div>`
}

const carouselNavigation = (total) => {
  const indicators = Array.from({ length: total }, (_, index) =>
    `<button class="carousel__segment" type="button" aria-label="Show image ${index + 1} of ${total}"${index === 0 ? ' aria-current="true"' : ' tabindex="-1"'}></button>`,
  )
  return `<div class="carousel__indicators" role="group" aria-label="Gallery image navigation">${indicators.join('')}</div>`
}

// Crédit d'une collab publiée par un autre créateur, avec le lien vers son post
const credit = (post) =>
  post.creator
    ? `<a class="card__credit" href="${post.url}" target="_blank" rel="noopener">with @${escapeHtml(post.creator)}</a>`
    : ''

// Une carte = le cadre + le titre court. Le format de la cover fixe la taille du cadre :
// changer de slide ne peut donc ni agrandir la tuile, ni déplacer les autres.
const card = (post) => {
  const title = escapeHtml(getTitle(post))
  const [cover] = post.images
  const hasSlides = post.images.length > 1
  return `
    <figure class="card" data-id="${post.id}">
      <div class="card__cover" style="aspect-ratio: ${cover.width} / ${cover.height}">
        ${hasSlides ? carousel(post, title) : slide(cover, title)}
      </div>
      ${hasSlides ? carouselNavigation(post.images.length) : ''}
      <figcaption class="card__title">${title}${credit(post)}</figcaption>
    </figure>
  `
}

const narrowGallery = window.matchMedia('(max-width: 900px)')

const galleryColumns = (hashtag) =>
  placePosts(withHashtag(hashtag), (narrowGallery.matches ? mobileLayout : layout)[hashtag])

const gallery = (hashtag) => {
  const html = galleryColumns(hashtag)
    .map((column) => `<div class="gallery__column">${column.map(card).join('')}</div>`)
  return `<div class="gallery" data-hashtag="${hashtag}">${html.join('')}</div>`
}

// La position de défilement indique quel segment activer.
const setupCarousel = (track) => {
  const navigation = track.parentElement.nextElementSibling
  const segments = [...navigation.querySelectorAll('button')]
  let activeIndex = 0
  let touchStart = null

  const slideWidth = () => track.firstElementChild.getBoundingClientRect().width

  const goTo = (index) => track.scrollTo({
    left: index * slideWidth(),
    behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
  })

  // Sur mobile, un geste horizontal quitte la slide de départ d’un seul cran.
  // Les gestes verticaux restent gérés par le navigateur.
  track.addEventListener('pointerdown', (event) => {
    if (event.pointerType !== 'touch' || !event.isPrimary) return
    touchStart = { x: event.clientX, y: event.clientY, index: activeIndex, pointerId: event.pointerId }
  })

  track.addEventListener('pointerup', (event) => {
    if (!touchStart || event.pointerId !== touchStart.pointerId) return
    const { x, y, index } = touchStart
    touchStart = null
    const dx = event.clientX - x
    const dy = event.clientY - y
    if (Math.abs(dx) < 20 || Math.abs(dx) <= Math.abs(dy)) return

    const next = index - Math.sign(dx)
    if (next >= 0 && next < segments.length) goTo(next)
  })

  track.addEventListener('pointercancel', (event) => {
    if (touchStart?.pointerId === event.pointerId) touchStart = null
  })

  const update = () => {
    // Bande sans largeur (masquée un instant) : impossible de savoir où on en est
    const width = slideWidth()
    if (width === 0) return
    const index = Math.max(0, Math.min(segments.length - 1, Math.round(track.scrollLeft / width)))
    if (index === activeIndex) return

    segments[activeIndex].removeAttribute('aria-current')
    segments[activeIndex].tabIndex = -1
    segments[index].setAttribute('aria-current', 'true')
    segments[index].tabIndex = 0
    activeIndex = index
  }

  segments.forEach((segment, index) => {
    segment.addEventListener('click', () => goTo(index))
  })
  navigation.addEventListener('keydown', (event) => {
    const index = segments.indexOf(event.target)
    const destination = {
      ArrowLeft: Math.max(0, index - 1),
      ArrowRight: Math.min(segments.length - 1, index + 1),
      Home: 0,
      End: segments.length - 1,
    }
    if (!Object.hasOwn(destination, event.key)) return

    event.preventDefault()
    segments[destination[event.key]].focus({ preventScroll: true })
    goTo(destination[event.key])
  })
  track.addEventListener('scroll', update, { passive: true })
  // La bande peut revenir au début sans défiler : on recale aussi quand sa taille change
  new ResizeObserver(update).observe(track)
}

document.querySelector('#app').innerHTML = `
  <main class="visuals">
    <a class="back" href="/">← MÉLINA</a>

    <header class="visuals__header">
      <h1>VISUALS</h1>
      <p>Visual experiments, characters and collaborations.</p>
    </header>

    <section class="series">
      <h2>ART EXPERIMENTS</h2>

      <h3>MAIN</h3>
      ${gallery('#meily_main')}

      <h3>ASTROLOGY</h3>
      ${gallery('#meily_astrology')}
    </section>

    <section class="series">
      <h2>COLLABS</h2>
      ${gallery('#meily_collab')}
    </section>
  </main>
`

document.querySelectorAll('.carousel__track').forEach(setupCarousel)

// Réutilise les cartes et leurs carrousels au passage d’une disposition à l’autre.
narrowGallery.addEventListener('change', () => {
  document.querySelectorAll('.gallery').forEach((gallery) => {
    const cards = new Map([...gallery.querySelectorAll('.card')].map((card) => [card.dataset.id, card]))
    const columns = galleryColumns(gallery.dataset.hashtag).map((posts) => {
      const column = document.createElement('div')
      column.className = 'gallery__column'
      column.append(...posts.map((post) => cards.get(post.id)))
      return column
    })
    gallery.replaceChildren(...columns)
  })
})
