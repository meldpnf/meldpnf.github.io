import './style.css'
import './contact.css'
import { projectFormEnabled } from './project-access.js'

// Types de demande proposés dans le formulaire
const enquiries = ['Creative project', 'Communication', 'Tech', 'Other']

// Questionnaires de projet : sans adresse, la catégorie est affichée « Coming soon »
const projectForms = [
  { name: 'Music', url: '/project/music/?from=contact' },
  { name: 'Visuals' },
  { name: 'Social' },
  { name: 'Dev' },
  { name: 'QA' },
]

const projectAccess = !projectFormEnabled ? '' : `
    <section class="projects" aria-labelledby="projects-title">
      <h2 id="projects-title">Start a project request</h2>
      <p>Answer a few questions to receive a personalised quote.</p>
      <ul>
        ${projectForms
          .map(({ name, url }) => url
            ? `<li><a href="${url}">${name}</a></li>`
            : `<li><span>${name} <small>Coming soon</small></span></li>`)
          .join('')}
      </ul>
    </section>

    <h2 class="contact__or">Or send a message</h2>
`

document.querySelector('#app').innerHTML = `
  <main class="contact">
    <a class="back" href="/">← MÉLINA</a>

    <h1 class="contact__title" aria-label="CONTACT">
      <span class="contact__creative" aria-hidden="true">CONT</span><span aria-hidden="true">ACT</span>
    </h1>

    ${projectAccess}

    <form class="form" action="https://formspree.io/f/mbgyrqbr" method="post">
      <div class="field">
        <label for="name">Name</label>
        <input id="name" name="name" type="text" autocomplete="name" required />
      </div>

      <div class="field">
        <label for="email">Email</label>
        <input id="email" name="email" type="email" autocomplete="email" required />
      </div>

      <fieldset class="field">
        <legend>Subject</legend>
        <div class="choices">
          ${enquiries
            .map(
              (enquiry, i) => `
          <label class="choice">
            <input type="radio" name="subject" value="${enquiry}"${i === 0 ? ' required' : ''} />
            <span>${enquiry}</span>
          </label>`,
            )
            .join('')}
        </div>
      </fieldset>

      <div class="field">
        <label for="message">Message</label>
        <textarea id="message" name="message" rows="6" required></textarea>
      </div>

      <button class="form__send" type="submit">SEND</button>
      <p class="form__status" role="status"></p>
    </form>

  </main>
`

const form = document.querySelector('.form')
const status = form.querySelector('.form__status')
const send = form.querySelector('.form__send')
const fields = [...form.querySelectorAll('input, textarea')]

const requiredMessages = {
  name: 'Please enter your name.',
  email: 'Please enter your email address.',
  subject: 'Please select a subject.',
  message: 'Please enter a message.',
}

// Utilise la validation HTML avec des messages en anglais, quelle que soit la langue du navigateur.
form.noValidate = true
form.addEventListener('submit', async (event) => {
  event.preventDefault()
  if (send.disabled) return

  const invalid = fields.find((field) => !field.validity.valid ||
    (field.required && field.type !== 'radio' && !field.value.trim()))
  if (invalid) {
    status.textContent = invalid.validity.typeMismatch
      ? 'Please enter a valid email address.'
      : requiredMessages[invalid.name]
    invalid.focus()
    return
  }

  const data = new FormData(form)
  send.disabled = true
  fields.forEach((field) => { field.disabled = true })
  status.textContent = 'Sending your message…'

  try {
    const response = await fetch(form.action, {
      method: 'POST',
      headers: { Accept: 'application/json' },
      body: data,
    })

    if (response.ok) {
      form.reset()
      status.textContent = 'Thank you! Your message has been sent.'
    } else {
      status.textContent = response.status === 429
        ? 'Too many messages were sent. Please wait a moment and try again.'
        : 'Your message could not be sent. Please try again later.'
    }
  } catch {
    status.textContent = 'Could not reach the form service. Please check your connection and try again.'
  } finally {
    fields.forEach((field) => { field.disabled = false })
    send.disabled = false
  }
})
