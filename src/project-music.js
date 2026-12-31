import './style.css'
import './contact.css'
import './music.css'
import './project.css'

// Questionnaire MUSIC (spécification : docs/specifications/music-questionnaire.md).
// Les options, les textes et toute la validation viennent du serveur Python (/api/music).
// Ici : l'affichage, les questions conditionnelles et la navigation entre les étapes.

const REVIEW = 6 // Après les 5 étapes : le récapitulatif
const RECURRING = 'Recurring deliveries'
const MULTIPLE = 'Multiple tracks'
const OVERALL = 'Overall volume'
const PER_ACTIVITY = 'Volume per activity'

// Une seule question à l'écran pour deux réponses enregistrées (portée + type de volume)
const VOLUME_MODES = {
  'Total number of tracks': { scope: OVERALL, type: 'Number of tracks' },
  'Total duration': { scope: OVERALL, type: 'Total duration' },
  'Different amounts per activity': { scope: PER_ACTIVITY },
  'Not sure yet': { scope: OVERALL, type: 'Not sure yet' },
}
// Le serveur signale un volume manquant sous ce nom : l'erreur s'affiche sous la question unique
const errorAliases = { 'music.volume_mode': 'music.overall_volume.type' }

const app = document.querySelector('#app')
const fromContact = new URLSearchParams(location.search).get('from') === 'contact'

let content // Options et textes reçus du serveur
let options
let answers
let step = 0 // 0 = introduction
let editing = null // Modification depuis le récapitulatif : copie des réponses avant modification
let libraryAsked = false // La question MUS-25 a-t-elle déjà été affichée ?
let activityAddedByMode = false // Activité 2 créée par « Different amounts per activity »
let submitted = false
let busy = false

// ─── Réponses : lues et écrites par chemin, ex. « music.activities.0.name » ───

const get = (path) => path.split('.').reduce((value, key) => value?.[key], answers)

const set = (path, value) => {
  const keys = path.split('.')
  const last = keys.pop()
  const parent = keys.reduce((object, key) => (object[key] ??= {}), answers)
  parent[last] = value
}

const emptyAnswers = () => ({
  project: {},
  music: { activities: [{}], volume_scope: OVERALL, overall_volume: {} },
  usage: {},
  delivery: { currency: content.default_currency },
  contact: {},
})

const activities = () => answers.music.activities
const isMultiple = () => get('project.project_type') === MULTIPLE
const isRecurring = () => get('usage.service_type') === RECURRING
const uses = (name) => (get('usage.uses') ?? []).includes(name)
const libraryApplies = () => isMultiple() && isRecurring()

// ─── Questions conditionnelles : le nom est écrit dans data-when, la précision dans data-arg ───

const conditions = {
  specificDuration: () => get('music.duration_preference') === 'Specific duration',
  requirements: (prefix) => get(`${prefix}.specific_requirements`) === 'Yes',
  activityVolumes: () => get('music.volume_scope') === PER_ACTIVITY,
  tracks: (prefix) => get(`${prefix}.type`) === 'Number of tracks',
  duration: (prefix) => get(`${prefix}.type`) === 'Total duration',
  use: (name) => uses(name),
  customLicence: () => get('usage.licence_duration') === 'Custom duration',
  recurring: isRecurring,
  otherFrequency: () => get('usage.delivery_frequency') === 'Other',
  library: libraryApplies,
  deadline: () => get('delivery.has_deadline') === 'Yes',
  budget: () => Boolean(get('delivery.amount')?.trim()),
  otherCurrency: () => get('delivery.currency') === 'Other',
}

// ─── Morceaux de HTML ───

const escapeHtml = (text) =>
  String(text).replace(/[&<>"]/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[char])

const when = (condition, html, arg = '') =>
  `<div class="when" data-when="${condition}" data-arg="${escapeHtml(arg)}" hidden>${html}</div>`

const idOf = (path) => path.replaceAll('.', '-')
const optionalMark = (optional) => (optional ? ' <small>(optional)</small>' : '')
const errorSlot = (path) => `<p class="field__error" id="${idOf(path)}-error" hidden></p>`
const hintText = (path, hint) => (hint ? `<p class="field__hint" id="${idOf(path)}-hint">${escapeHtml(hint)}</p>` : '')

const field = (path, label, { optional, example, hint, multiline, attributes = '' } = {}) => {
  const id = idOf(path)
  const value = escapeHtml(get(path) ?? '')
  const common = `id="${id}" name="${path}" aria-describedby="${hint ? `${id}-hint ` : ''}${id}-error"${optional ? '' : ' aria-required="true"'} ${attributes}`
  return `
    <div class="field" data-field="${path}">
      <label for="${id}">${escapeHtml(label)}${example ? ` <small>(${escapeHtml(example)})</small>` : ''}${optionalMark(optional)}</label>
      ${hintText(path, hint)}
      ${multiline ? `<textarea ${common} rows="3">${value}</textarea>` : `<input type="text" ${common} value="${value}" />`}
      ${errorSlot(path)}
    </div>`
}

const number = (path, label, settings = {}) =>
  field(path, label, { ...settings, attributes: 'inputmode="numeric" autocomplete="off"' })

const choice = (path, label, list, { multiple, optional, hint, value = get(path) } = {}) => {
  const selected = [value ?? []].flat()
  return `
    <fieldset class="field" data-field="${path}" aria-describedby="${hint ? `${idOf(path)}-hint ` : ''}${idOf(path)}-error">
      <legend>${escapeHtml(label)}${optionalMark(optional)}${multiple ? ' <small>(one or more)</small>' : ''}</legend>
      ${hintText(path, hint)}
      <div class="choices">
        ${list.map((option) => `
          <label class="choice">
            <input type="${multiple ? 'checkbox' : 'radio'}" name="${path}" value="${escapeHtml(option)}"${selected.includes(option) ? ' checked' : ''} />
            <span>${escapeHtml(option)}</span>
          </label>`).join('')}
      </div>
      ${optional ? `<button class="text-button" type="button" data-clear="${path}">Clear answer</button>` : ''}
      ${errorSlot(path)}
    </fieldset>`
}

const pair = (first, second) => `<div class="pair">${first}${second}</div>`

const group = (title, html) => `<section class="group"><h3>${title}</h3>${html}</section>`

// ─── Les 5 étapes ───

const musicDetails = (prefix) => `
  ${field(`${prefix}.musical_style`, 'Musical style & atmosphere')}
  ${field(`${prefix}.musical_references`, 'Musical references', { optional: true })}
  ${choice(`${prefix}.specific_requirements`, 'Do you have any specific musical or technical requirements?', options.specific_requirements)}
  ${when('requirements', field(`${prefix}.requirements_details`, 'Please describe your requirements', { multiline: true }), prefix)}`

const volume = (prefix) => `
  ${choice(`${prefix}.type`, 'How much music do you need?', options.volume_type)}
  ${volumeAmounts(prefix)}`

const volumeAmounts = (prefix) => `
  ${when('tracks', number(`${prefix}.track_count`, 'Approximate number of tracks'), prefix)}
  ${when('duration', pair(number(`${prefix}.duration_hours`, 'Hours'), number(`${prefix}.duration_minutes`, 'Minutes')), prefix)}`

const volumeMode = () => Object.keys(VOLUME_MODES).find((mode) => {
  const { scope, type } = VOLUME_MODES[mode]
  return scope === get('music.volume_scope') && type === get('music.overall_volume.type')
})

const multipleTracks = () => `
  ${group('Volume', `
    ${choice('music.volume_mode', 'How much music do you need?', Object.keys(VOLUME_MODES), { value: volumeMode() })}
    ${volumeAmounts('music.overall_volume')}
  `)}
  ${activities().map((_, index) => group(`Activity ${index + 1}`, `
    ${field(`music.activities.${index}.name`, 'Activity or context', { example: 'e.g. relaxation, restaurant ambience, boxing classes, TikTok videos' })}
    ${musicDetails(`music.activities.${index}`)}
    ${when('activityVolumes', volume(`music.activities.${index}.volume`))}
    ${activities().length > 1 ? `<button class="text-button" type="button" data-remove="${index}" aria-label="Remove activity ${index + 1}">Remove activity</button>` : ''}
  `)).join('')}
  <button class="secondary" type="button" data-add>Add another activity</button>`

const singleTrack = () => `
  ${choice('music.duration_preference', 'Do you have a duration in mind?', options.duration_preference)}
  ${when('specificDuration', pair(number('music.duration_minutes', 'Minutes'), number('music.duration_seconds', 'Seconds')))}
  ${musicDetails('music.activities.0')}`

// Rappel en lecture seule du texte saisi à l'étape 1
const projectReminder = () => `
  <section class="reminder">
    <h3>Your project</h3>
    <p>${escapeHtml(get('project.description') ?? '')}</p>
  </section>`

const steps = {
  1: () => `
    ${field('project.description', 'What is your project or business activity?', { multiline: true })}
    ${choice('project.project_type', 'What kind of music project do you have in mind?', options.project_type, { hint: 'A music library counts as Multiple tracks.' })}`,

  2: () => {
    if (isMultiple()) return projectReminder() + multipleTracks()
    return projectReminder() + (get('project.project_type') === 'Single track' ? singleTrack() : musicDetails('music.activities.0'))
  },

  3: () => `
    ${choice('usage.uses', 'How will the music be used?', options.uses, { multiple: true })}
    ${when('use', group('Physical venues', number('usage.number_of_locations', 'Number of locations')), 'Physical venues')}
    ${when('use', group('Digital content', `
      ${choice('usage.digital_platforms', 'Where will the music be used?', options.digital_platforms, { multiple: true })}
      ${choice('usage.monetised', 'Will the content be monetised?', options.monetised)}`), 'Digital content')}
    ${when('use', group('Advertising', choice('usage.advertising_channels', 'Where will the advertisement be broadcast?', options.advertising_channels, { multiple: true })), 'Advertising')}
    ${when('use', group('Events', `
      ${choice('usage.event_type', 'What type of event is it?', options.event_type)}
      ${choice('usage.event_frequency', 'Is this a one-time or recurring event?', options.event_frequency)}`), 'Events')}
    ${field('usage.additional_usage_info', 'Additional usage information', { optional: true, multiline: true })}
    ${choice('usage.licence_duration', 'How long do you intend to use the music?', options.licence_duration)}
    ${when('customLicence', field('usage.custom_duration', 'Please specify the duration'))}
    ${choice('usage.exclusivity', 'Would you like the music to be reserved exclusively for your project?', options.exclusivity, { hint: content.exclusivity_help })}
    ${choice('usage.service_type', 'What type of service are you looking for?', options.service_type)}
    ${when('recurring', `
      ${choice('usage.delivery_frequency', 'How often would you like to receive new music?', options.delivery_frequency)}
      ${when('otherFrequency', field('usage.frequency_details', 'Please specify the frequency'))}`)}
    ${when('library', choice('usage.library_evolution', 'How would you like your music library to evolve?', options.library_evolution, { optional: true }))}`,

  4: () => `
    ${choice('delivery.has_deadline', 'Do you have a delivery deadline?', options.has_deadline)}
    ${when('deadline', field('delivery.deadline', 'Exact or approximate deadline', {
      hint: `E.g. 15 March 2027, Around March, Within 3 months.${isRecurring() ? ' For recurring deliveries, this is the deadline of the first delivery.' : ''}`,
    }))}
    ${field('delivery.amount', 'Do you have a budget in mind?', { optional: true, hint: 'Amount, e.g. 1500 or 1500.50', attributes: 'inputmode="decimal" autocomplete="off"' })}
    ${when('budget', `
      ${choice('delivery.currency', 'Currency', options.currency)}
      ${when('otherCurrency', field('delivery.other_currency', 'Please specify the currency'))}
      ${isRecurring() ? choice('delivery.budget_scope', 'Does this budget apply per delivery or to the whole project?', options.budget_scope) : ''}`)}`,

  5: () => `
    ${field('contact.full_name', 'Full name', { attributes: 'autocomplete="name"' })}
    ${field('contact.email', 'Email address', { attributes: 'autocomplete="email" inputmode="email" autocapitalize="off" spellcheck="false"' })}
    ${field('contact.company', 'Company / Organisation', { optional: true, attributes: 'autocomplete="organization"' })}
    ${field('contact.additional_info', 'Additional information', { optional: true, multiline: true })}`,
}

// ─── Affichage ───

app.innerHTML = `
  <main class="music project">
    <a class="back" href="${fromContact ? '/contact/' : '/music/'}">← ${fromContact ? 'CONTACT' : 'MUSIC'}</a>
    <h1 class="project__title">Music project</h1>
    <div class="project__content"><p role="status">Loading…</p></div>
  </main>`

const container = app.querySelector('.project__content')

// Nouvel écran : on remonte en haut et on place le focus sur le titre (clavier, lecteurs d'écran)
const show = (html) => {
  container.innerHTML = html
  const heading = container.querySelector('h2')
  heading.tabIndex = -1
  heading.focus({ preventScroll: true })
  scrollTo({ top: step === 0 ? 0 : app.querySelector('.project__title').offsetTop - 24, behavior: 'instant' })
}

const paragraphs = (text) =>
  text.trim().split(/\n\s*\n/)
    .map((part) => `<p>${escapeHtml(part.replaceAll('\n', ' '))
      .replace(/https:\/\/\S+/g, (url) => `<a href="${url}" target="_blank" rel="noopener noreferrer">${url}</a>`)}</p>`)
    .join('')

const showIntroduction = () => {
  step = 0
  show(`
    <h2>Tell me about your project</h2>
    ${paragraphs(content.introduction)}
    <details class="licensing">
      <summary>Learn more about music licensing</summary>
      ${content.licensing_info.map(({ title, text }) => `
        <details><summary>${escapeHtml(title)}</summary>${paragraphs(text)}</details>`).join('')}
    </details>
    <div class="actions"><button class="primary" type="button" data-start>Start my project</button></div>`)
}

const progress = (current) => {
  const total = content.step_titles.length
  const title = current > total ? 'Review' : content.step_titles[current - 1]
  return `
    <div class="progress">
      <p>${current > total ? 'Final check' : `Step ${current} of ${total}`} — ${escapeHtml(title)}</p>
      <div class="progress__bar" aria-hidden="true">
        ${content.step_titles.map((_, index) => `<span${index < current ? ' class="done"' : ''}></span>`).join('')}
      </div>
    </div>`
}

const arrow = (symbol) => `<span aria-hidden="true">${symbol}</span>`

const showStep = (number, { notice = '', errors } = {}) => {
  step = number
  show(`
    ${progress(number)}
    <h2>${escapeHtml(content.step_titles[number - 1])}</h2>
    ${notice ? `<p class="notice" role="status">${escapeHtml(notice)}</p>` : ''}
    <form class="form" novalidate>
      ${steps[number]()}
      <p class="form__status" role="alert"></p>
      <div class="actions actions--split">
        <button class="secondary" type="button" ${editing ? 'data-cancel>Cancel' : `data-back>${arrow('←')} Back`}</button>
        <button class="primary" type="submit">${editing ? 'Save changes' : `${number === 5 ? 'Review my request' : 'Next'} ${arrow('→')}`}</button>
      </div>
    </form>`)
  refresh()
  if (errors) showErrors(errors)
}

// Affiche ou masque les questions conditionnelles. Les réponses masquées sont gardées,
// mais le serveur les exclut du récapitulatif et de la demande (MUS-31).
const refresh = () => {
  container.querySelectorAll('[data-when]').forEach((block) => {
    block.hidden = !conditions[block.dataset.when](block.dataset.arg)
  })
  container.querySelectorAll('[data-clear]').forEach((button) => {
    button.hidden = !get(button.dataset.clear)
  })
  if (step === 3) libraryAsked = libraryApplies()
}

// Après un passage entre volume global et volume par activité, l'ancien volume est redemandé
const setScope = (scope) => {
  if (scope === get('music.volume_scope')) return
  answers.music.volume_scope = scope
  answers.music.overall_volume = {}
  activities().forEach((activity) => { delete activity.volume })
}

// Choix d'un mode de volume. Le volume par activité demande au moins deux activités (MUS-10).
const setVolumeMode = (mode) => {
  const { scope, type } = VOLUME_MODES[mode]
  setScope(scope)
  if (scope === PER_ACTIVITY && activities().length === 1) {
    activities().push({})
    activityAddedByMode = true
  } else if (scope === OVERALL && activityAddedByMode) {
    // L'activité ajoutée automatiquement est retirée si elle est restée vide
    if (Object.values(activities()[1]).every((value) => !value?.trim())) activities().pop()
    activityAddedByMode = false
  }
  if (type) set('music.overall_volume.type', type)
}

const clearError = (path) => {
  const wrapper = container.querySelector(`[data-field="${path}"]`)
  const slot = wrapper?.querySelector('.field__error')
  if (!slot) return
  slot.hidden = true
  slot.textContent = ''
  wrapper.querySelectorAll('input, textarea').forEach((input) => input.removeAttribute('aria-invalid'))
}

const setStatus = (text) => {
  const status = container.querySelector('.form__status')
  if (status) status.textContent = text
}

const showErrors = (errors) => {
  container.querySelectorAll('[data-field]').forEach((wrapper) => clearError(wrapper.dataset.field))
  let first = null
  container.querySelectorAll('[data-field]').forEach((wrapper) => {
    const { field: name } = wrapper.dataset
    const message = errors[errorAliases[name] ?? name]
    if (!message) return
    const slot = wrapper.querySelector('.field__error')
    slot.textContent = message
    slot.hidden = false
    wrapper.querySelectorAll('input, textarea').forEach((input) => input.setAttribute('aria-invalid', 'true'))
    first ??= wrapper.querySelector('input, textarea')
  })
  first?.focus()
  setStatus('Please check the highlighted answers.')
}

// ─── Échanges avec le serveur ───

const UNAVAILABLE = 'The questionnaire service is not available right now. Your answers are still here: please try again.'

const callApi = async (path, body) => {
  const response = await fetch(`/api/music/${path}`, body && {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await response.json()
  if (!response.ok && response.status !== 422) {
    throw Object.assign(new Error(data.message), { known: response.status === 413 })
  }
  return data
}

// Une seule action à la fois : un double-clic n'envoie rien en double
const run = async (action) => {
  if (busy) return
  busy = true
  setStatus('')
  container.querySelectorAll('.actions button').forEach((button) => { button.disabled = true })
  try {
    await action()
  } catch (error) {
    setStatus(error.known ? error.message : UNAVAILABLE)
  } finally {
    busy = false
    container.querySelectorAll('.actions button').forEach((button) => { button.disabled = false })
  }
}

const sections = ['project', 'music', 'usage', 'delivery', 'contact']
const goToFirstError = (errors, notice) => {
  const number = sections.findIndex((section) => Object.keys(errors).some((path) => path.startsWith(`${section}.`))) + 1
  editing ??= structuredClone(answers)
  showStep(number, { errors, notice })
}

// ─── Navigation ───

const submitStep = async () => {
  const { errors } = await callApi('check', { step, answers })
  if (Object.keys(errors).length) return showErrors(errors)
  if (!editing && step < 5) return showStep(step + 1)

  // Modification depuis le récapitulatif : revoir ce qui dépend du changement (MUS-29, MUS-31)
  if (editing && step === 1 && editing.project.project_type !== answers.project.project_type) {
    return showStep(2, { notice: 'Your project type has changed: please review your music requirements.' })
  }
  if (editing && libraryApplies() && !libraryAsked) {
    return showStep(3, { notice: 'One more question about your music library.' })
  }
  await showReview()
}

const showReview = async () => {
  const { errors, summary } = await callApi('check', { answers })
  if (Object.keys(errors).length) {
    return goToFirstError(errors, 'A few more details are needed after your changes.')
  }
  editing = null
  if (!libraryApplies()) libraryAsked = false
  step = REVIEW
  show(`
    ${progress(REVIEW)}
    <h2>Project summary</h2>
    ${summary.map(({ title, lines }, index) => `
      <section class="summary">
        <h3>${escapeHtml(title)}</h3>
        <button class="text-button" type="button" data-edit="${index + 1}" aria-label="Edit ${escapeHtml(title)}">Edit</button>
        <ul>${lines.map(summaryLine).join('')}</ul>
      </section>`).join('')}
    <p>Submitting this request does not commit you to any purchase.</p>
    <p class="form__status" role="alert"></p>
    <div class="actions"><button class="primary" type="button" data-submit>Submit my request</button></div>`)
}

const summaryLine = (line) => {
  const text = line.trim()
  const colon = text.indexOf(': ')
  const nested = line.startsWith('    ') ? ' class="nested"' : ''
  return `<li${nested}><span>${escapeHtml(text.slice(0, colon))}</span> ${escapeHtml(text.slice(colon + 2))}</li>`
}

const submitRequest = async () => {
  const { errors } = await callApi('requests', { answers })
  if (errors) return goToFirstError(errors, 'Please check your answers.')
  submitted = true
  show(`
    <h2>Thank you!</h2>
    <p>Your request has been received. I will read it and get back to you by email.</p>
    <p>Submitting this request does not commit you to any purchase.</p>
    <div class="actions"><a class="secondary" href="/music/">Back to Music</a></div>`)
}

// ─── Actions de la personne ───

container.addEventListener('input', ({ target }) => {
  const path = target.name
  if (!path) return
  if (path === 'music.volume_mode') {
    setVolumeMode(target.value)
    showStepAgain('input[name="music.volume_mode"]:checked')
    return
  }
  if (target.type === 'checkbox') {
    set(path, [...container.querySelectorAll(`input[name="${path}"]:checked`)].map((input) => input.value))
  } else {
    set(path, target.value)
  }
  clearError(path)
  refresh()
})

// Reconstruit l'étape sans remonter en haut, puis replace le focus
const showStepAgain = (focusSelector) => {
  const position = scrollY
  showStep(step)
  scrollTo({ top: position, behavior: 'instant' })
  container.querySelector(focusSelector)?.focus()
}

container.addEventListener('submit', (event) => {
  event.preventDefault()
  run(submitStep)
})

container.addEventListener('click', ({ target }) => {
  const button = target.closest('button')
  if (!button || busy) return
  const { dataset } = button

  if ('start' in dataset) showStep(1)
  else if ('back' in dataset) step === 1 ? showIntroduction() : showStep(step - 1)
  else if ('submit' in dataset) run(submitRequest)
  else if ('edit' in dataset) {
    editing = structuredClone(answers)
    showStep(Number(dataset.edit))
  } else if ('cancel' in dataset) {
    answers = editing
    activityAddedByMode = false
    run(showReview)
  } else if ('add' in dataset) {
    activities().push({})
    activityAddedByMode = false
    showStepAgain(`#music-activities-${activities().length - 1}-name`)
  } else if ('remove' in dataset) {
    activities().splice(Number(dataset.remove), 1)
    activityAddedByMode = false
    if (activities().length === 1) setScope(OVERALL) // MUS-10
    showStepAgain('[data-add]')
  } else if ('clear' in dataset) {
    set(dataset.clear, undefined)
    const inputs = container.querySelectorAll(`input[name="${dataset.clear}"]`)
    inputs.forEach((input) => { input.checked = false })
    refresh()
    inputs[0].focus()
  }
})

// Prévenir avant de quitter la page avec des réponses non envoyées
addEventListener('beforeunload', (event) => {
  if (step > 0 && !submitted) event.preventDefault()
})

const load = async () => {
  try {
    content = await callApi('form')
    options = content.options
    answers = emptyAnswers()
    showIntroduction()
  } catch {
    container.innerHTML = `
      <h2>Questionnaire unavailable</h2>
      <p role="alert">The questionnaire service is not available right now. Please try again later, or <a href="/contact/">send me a message</a>.</p>`
  }
}

load()
