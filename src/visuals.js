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
      <div class="card__cover" role="button" tabindex="0" aria-haspopup="dialog" aria-label="Enlarge ${title}" style="aspect-ratio: ${cover.width} / ${cover.height}">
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

// Un geste vertical reste natif. Un geste horizontal se décide indépendamment du clic.
const setupSwipe = (surface, { onStart, onMove, onEnd, onTap }) => {
  let gesture
  let suppressClick = false

  surface.addEventListener('pointerdown', (event) => {
    if (!event.isPrimary) return
    suppressClick = event.pointerType === 'touch'
    if (!suppressClick) return

    gesture = { id: event.pointerId, x: event.clientX, y: event.clientY, time: event.timeStamp }
    onStart?.()
  })

  surface.addEventListener('pointermove', (event) => {
    if (event.pointerId !== gesture?.id) return
    const dx = event.clientX - gesture.x
    const dy = event.clientY - gesture.y
    if (!gesture.axis && Math.max(Math.abs(dx), Math.abs(dy)) >= 7) {
      gesture.axis = Math.abs(dx) > Math.abs(dy) * 1.15 ? 'horizontal' : 'vertical'
    }
    if (gesture.axis === 'horizontal') onMove?.(dx)
  })

  const finish = (event) => {
    if (event.pointerId !== gesture?.id) return
    const dx = event.clientX - gesture.x
    const dy = event.clientY - gesture.y
    const cancelled = event.type === 'pointercancel'
    const distance = Math.abs(dx)
    const threshold = event.timeStamp - gesture.time <= 180 ? 9 : 14
    const horizontal = gesture.axis === 'horizontal' ||
      (!gesture.axis && distance > Math.abs(dy) * 1.15)
    const step = !cancelled && horizontal && distance >= threshold ? -Math.sign(dx) : 0

    const tap = !cancelled && !gesture.axis && Math.max(distance, Math.abs(dy)) < 7
    gesture = null
    onEnd?.(step)
    if (tap) onTap?.()
  }

  surface.addEventListener('pointerup', finish)
  surface.addEventListener('pointercancel', finish)
  surface.addEventListener('click', (event) => {
    if (event.detail === 0 || !suppressClick) return
    event.preventDefault()
    event.stopImmediatePropagation()
  }, true)
}

// La position de défilement indique quel segment activer.
const setupCarousel = (cover, track, open) => {
  const navigation = track.parentElement.nextElementSibling
  const segments = [...navigation.querySelectorAll('button')]
  let activeIndex = 0
  let startIndex = 0

  const slideWidth = () => track.firstElementChild.getBoundingClientRect().width

  const goTo = (index) => track.scrollTo({
    left: index * slideWidth(),
    behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
  })

  setupSwipe(cover, {
    onTap: open,
    onStart: () => { startIndex = activeIndex },
    onMove: (dx) => {
      const width = slideWidth()
      track.classList.add('carousel__track--dragging')
      track.scrollLeft = startIndex * width - Math.max(-width, Math.min(width, dx))
    },
    onEnd: (step) => {
      const dragged = track.classList.contains('carousel__track--dragging')
      track.classList.remove('carousel__track--dragging')
      if (!dragged && !step) return

      goTo(Math.max(0, Math.min(segments.length - 1, startIndex + step)))
      update()
    },
  })

  const update = () => {
    // Bande sans largeur (masquée un instant) : impossible de savoir où on en est
    const width = slideWidth()
    if (width === 0 || track.classList.contains('carousel__track--dragging')) return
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
  return () => activeIndex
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

  <dialog class="visuals-lightbox" aria-label="Image viewer">
    <button class="visuals-lightbox__close" type="button" aria-label="Close image viewer" autofocus>×</button>
    <div class="visuals-lightbox__stage"><img alt="" /></div>
    <div class="visuals-lightbox__controls">
      <button type="button" data-lightbox-step="-1" aria-label="Previous image">←</button>
      <span class="visuals-lightbox__status" role="status"></span>
      <button type="button" data-lightbox-step="1" aria-label="Next image">→</button>
    </div>
  </dialog>
`

const lightbox = document.querySelector('.visuals-lightbox')
const lightboxImage = lightbox.querySelector('img')
const lightboxControls = lightbox.querySelector('.visuals-lightbox__controls')
const lightboxStatus = lightbox.querySelector('.visuals-lightbox__status')
const closeLightbox = lightbox.querySelector('.visuals-lightbox__close')
const [previousImage, nextImage] = lightboxControls.querySelectorAll('button')
let viewedImages = []
let viewedIndex = 0
let lightboxOrigin

const showImage = (index) => {
  viewedIndex = index
  const image = viewedImages[index]
  lightboxImage.alt = image.alt
  lightboxImage.src = image.getAttribute('src')
  lightboxControls.hidden = viewedImages.length === 1
  lightboxStatus.textContent = `${index + 1} / ${viewedImages.length}`
  previousImage.disabled = index === 0
  nextImage.disabled = index === viewedImages.length - 1
}

const stepLightbox = (step) => {
  const next = viewedIndex + step
  if (step && next >= 0 && next < viewedImages.length) {
    showImage(next)
    if (document.activeElement?.disabled) {
      (step > 0 ? previousImage : nextImage).focus({ preventScroll: true })
    }
  }
}

for (const [button, action] of [
  [closeLightbox, () => lightbox.close()],
  [previousImage, () => stepLightbox(-1)],
  [nextImage, () => stepLightbox(1)],
]) {
  button.addEventListener('click', action)
  setupSwipe(button, { onTap: action })
}
lightbox.addEventListener('keydown', (event) => {
  if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return
  event.preventDefault()
  stepLightbox(event.key === 'ArrowLeft' ? -1 : 1)
})
setupSwipe(lightbox.querySelector('.visuals-lightbox__stage'), { onEnd: stepLightbox })
lightbox.addEventListener('close', () => {
  lightboxImage.removeAttribute('src')
  const { cover, x, y } = lightboxOrigin
  cover.focus({ preventScroll: true })
  window.scrollTo({ left: x, top: y, behavior: 'instant' })
})

document.querySelectorAll('.card__cover').forEach((cover) => {
  const track = cover.querySelector('.carousel__track')

  const open = () => {
    lightboxOrigin = { cover, x: window.scrollX, y: window.scrollY }
    viewedImages = [...cover.querySelectorAll('img')]
    showImage(currentIndex())
    lightbox.showModal()
  }

  const currentIndex = track ? setupCarousel(cover, track, open) : () => 0
  if (!track) setupSwipe(cover, { onTap: open })

  cover.addEventListener('click', open)
  cover.addEventListener('keydown', (event) => {
    if (event.key !== 'Enter' && event.key !== ' ') return
    event.preventDefault()
    open()
  })
})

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
