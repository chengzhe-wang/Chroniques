const $ = (s) => document.querySelector(s)
const app = $('#app'),
  modal = $('#modal'),
  busy = $('#busy')
const worlds = {
  grece: [
    'Mythologie grecque',
    'Entre les dieux et les mortels, chaque serment a un prix.',
    'Une navigatrice rusée qui connaît les constellations et redoute les oracles.',
  ],
  enquete: [
    'Enquête paranormale',
    'Suivez les traces de l’impossible dans la France des années 1920.',
    'Un journaliste sceptique, observateur et habile à délier les langues.',
  ],
  fantasy: [
    'Fantasy médiévale',
    'Parcourez des royaumes oubliés où la magie laisse des cicatrices.',
    'Une archère des bois, rapide et discrète, qui se méfie des puissants.',
  ],
}
const icons = {
  swords:
    '<path d="M3 3l5 1 11 11-4 4L4 8zM14 20l6-6m-3 3 5 5M14 7l3-3 4-1-1 5-3 3M7 14l-2 2 3 3 2-2m-6-3 6 6m-4-2-4 4"/>',
  book: '<path d="M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4 3q-1 .4-1 2m0 3h.01"/>',
  right: '<path d="M4 12h16m-7-7 7 7-7 7"/>',
  back: '<path d="M20 12H4m7-7-7 7 7 7"/>',
  close: '<path d="m6 6 12 12M6 18 18 6"/>',
  reload: '<path d="M4 10a8 8 0 1 1 1 7M4 4v6h6"/>',
  edit: '<path d="m4 16 12-12a3 3 0 0 1 4 4L8 20l-5 1ZM14 6l4 4"/>',
  send: '<path d="M3 3l18 9-18 9 4-9Zm4 9h14"/>',
  heart: '<path d="M12 21 3 12C-2 5 7 0 12 7 17 0 26 5 21 12Z" fill="currentColor"/>',
  bag: '<path d="M4 9q0-5 8-5t8 5v12H4ZM9 4V2h6v2M8 21v-8h8v8M4 10h16"/>',
  pin: '<path d="M12 22S4 14 4 9a8 8 0 1 1 16 0c0 5-8 13-8 13Z"/><circle cx="12" cy="9" r="2"/>',
  check: '<path d="m4 12 5 5L21 5"/>',
  star: '<path d="m12 1 2.5 8.5L23 12l-8.5 2.5L12 23l-2.5-8.5L1 12l8.5-2.5Z"/>',
}
const icon = (k) =>
  `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[k]}</svg>`
const esc = (value) =>
  String(value ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  )
const art = (w, i) => paysage(w, i).replace('viewBox="0 0 1600 1000"', 'viewBox="710 112 880 740"')
const btn = (go, label, cls = 'plain') => `<button class="${cls}" data-go="${go}">${label}</button>`
const back = (go) => btn(go, icon('back') + ' Retour', 'back')
const stats = ['Force', 'Agilité', 'Intelligence', 'Charisme']
const acts = ['La découverte', 'L’exploration', 'La confrontation', 'Le dénouement']
const roman = ['I', 'II', 'III', 'IV']
const rich = (t) =>
  esc(t)
    .replace(/\\?\*+/g, '')
    .replace(/«([^»]+)»/g, '<em>«$1»</em>')
let config = { modele: 'qwen3:4b', nom: '', niveau: 'Normal', description: '' },
  profil,
  state,
  selected = '',
  timer
let saves = [],
  health,
  current = ''
$('#art').innerHTML = paysage()
$('[data-go="saves"]').innerHTML = icon('book') + '<span>Mes parties</span>'
$('[data-go="help"]').innerHTML = icon('help') + '<span>Comment jouer</span>'
async function api(url, body) {
  let r
  try {
    r = await fetch(
      '/api/' + url,
      body
        ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
        : { cache: 'no-store' },
    )
  } catch {
    throw Error('Le serveur est hors ligne. Relancez Chroniques puis réessayez.')
  }
  if (!r.ok) {
    let d = await r.json().catch(() => ({}))
    throw Error(
      typeof d.detail === 'string'
        ? d.detail
        : 'Impossible de valider la demande. Vérifiez votre saisie.',
    )
  }
  return r.json()
}
function warn(msg) {
  if (modal.open) modal.close()
  $('#alert').innerHTML = esc(msg) + btn('hide', icon('close'))
  $('#alert').hidden = false
  clearTimeout(timer)
  timer = setTimeout(() => ($('#alert').hidden = true), 10000)
}
async function wait(title, fn) {
  if (busy.open) return
  $('#alert').hidden = true
  $('#waitTitle').textContent = title
  $('#seconds').textContent = '0 s'
  busy.showModal()
  let t = 0
  const interval = setInterval(() => ($('#seconds').textContent = ++t + ' s'), 1000)
  try {
    await fn()
  } catch (err) {
    warn(err.message)
  } finally {
    clearInterval(interval)
    busy.close()
  }
}
busy.oncancel = (e) => e.preventDefault()
function page(key, html) {
  current = key
  document.body.dataset.page = key
  modal.close()
  app.innerHTML = html
  window.scrollTo(0, 0)
}
function popup(title, html) {
  modal.innerHTML = `<div class="modalTitle"><h2>${title}</h2><button aria-label="Fermer" data-go="close">${icon('close')}</button></div>${html}`
  if (!modal.open) modal.showModal()
  modal.scrollTop = 0
}
modal.addEventListener('click', (e) => {
  const r = modal.getBoundingClientRect()
  if (
    e.target === modal &&
    (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
  )
    modal.close()
})
function localStatus() {
  if (!health) return ''
  return health.pret
    ? ''
    : `<p class="offline">Ouvrez Ollama et installez ${esc(health.modele)} pour jouer. ${btn('status', 'Vérifier')}</p>`
}
async function home() {
  page(
    'home',
    `<section class="hero">
    <div class="eyebrow"><i></i> Aventure interactive</div>
    <h1>Chroniques</h1>
    <p>Trois univers à explorer.<br>Une histoire qui s’écrit au fil de vos choix.</p>
    <div class="start">${btn('worlds', 'Nouvelle aventure ' + icon('right'), 'primary')}<span id="resume"></span></div>
    <div id="status"></div>
  </section>`,
  )
  try {
    const fresh = await Promise.all([api('statut'), api('parties')])
    if (current !== 'home') return
    health = fresh[0]
    saves = fresh[1]
    const last = saves.find((s) => !s.fin)
    $('#resume').innerHTML = last ? btn('load:' + last.id, icon('book') + ' Continuer', 'secondary') : ''
    $('#status').innerHTML = localStatus()
  } catch (e) {
    warn(e.message)
  }
}
function chooseWorld() {
  config = { modele: health?.modele || 'qwen3:4b', nom: '', niveau: 'Normal', description: '' }
  page(
    'worlds',
    `<section class="chooser">${back('home')}<div class="center">
    <div class="eyebrow">Nouvelle aventure</div><h1>Choisissez votre univers</h1></div>
    <div class="worlds">${Object.entries(worlds)
      .map(
        ([k, w]) => `
      <button class="world" data-go="world:${k}"><div class="cover">${art(k, k)}</div>
      <div class="worldText"><h2>${w[0]}</h2><p>${w[1]}</p><strong>Explorer ${icon('right')}</strong></div></button>`,
      )
      .join('')}</div>
  </section>`,
  )
}
function create() {
  const w = worlds[config.univers]
  page(
    'create',
    `<section class="setup">${back('worlds')}
  <div class="box split"><div class="poster">${art(config.univers, 'poster')}<h2>${w[0]}</h2></div>
  <form id="create">
  <div class="eyebrow">Votre personnage</div><h1>Qui êtes-vous ?</h1>
  <label for="nom">Nom</label><input id="nom" name="nom" required maxlength="32" value="${esc(config.nom)}" placeholder="Nom du personnage">
  <label for="description">Portrait</label><textarea rows="4" name="description" id="description" required maxlength="600" placeholder="${w[2]}">${esc(config.description)}</textarea>
  <small>Vos talents et vos faiblesses guideront la création de votre fiche.</small>
  <fieldset><legend>Difficulté</legend><div class="levels">${['Facile', 'Normal', 'Difficile'].map((l, i) => `<label><input type="radio" name="niveau" value="${l}" ${config.niveau === l ? 'checked' : ''}><span>${l}<small>${120 - 20 * i} PV</small></span></label>`).join('')}</div></fieldset>
  ${
    health?.modeles?.length > 1
      ? `<div class="model"><label for="model">Narrateur local</label>
    <select name="modele" id="model"><option value="qwen3:4b">Qwen3 4B · rapide</option><option value="qwen3:8b" ${config.modele === 'qwen3:8b' ? 'selected' : ''}>Qwen3 8B · plus lent</option></select></div>`
      : ''
  }
  <button class="primary">Créer ma fiche ${icon('right')}</button></form></div></section>`,
  )
}
const bars = (p) =>
  `<div class="stats">${stats.map((k) => `<div><span>${k}</span><b>${p[k]}</b><meter min="0" max="10" value="${p[k]}"></meter></div>`).join('')}</div>`
function generate() {
  return wait('Le portrait prend forme…', async () => {
    profil = await api('personnage', config)
    page(
      'profile',
      `<section class="setup">${back('create')}<div class="box split"><div class="poster">${art(config.univers, 'sheet')}<h2>${worlds[config.univers][0]}</h2></div><div class="sheet">
      <div class="eyebrow">${esc(profil.metier)} · ${config.niveau}</div><h1>${esc(config.nom)}</h1>
      <p>${esc(profil.portrait)}</p>${bars(profil)}
      ${btn('start', 'Découvrir l’histoire ' + icon('right'), 'primary')}
      ${btn('reroll', icon('reload') + ' Générer une autre fiche', 'again')}
    </div></div></section>`,
    )
  })
}
function prologue(s) {
  state = s
  const w = s.config.univers,
    q = s.quete
  page(
    'intro',
    `<section class="setup intro">
    <article class="box split">
      <div class="poster">${art(w, 'prologue')}<div><div class="eyebrow">${worlds[w][0]}</div><h2>${esc(q.lieu)}</h2></div></div>
      <div class="sheet">
        <div class="eyebrow"><i></i> Prologue</div>
        <h1>${esc(q.titre)}</h1>
        <p class="prose">${rich(q.histoire)}</p>
        <div class="mission">
         <h3>${icon('star')}Votre objectif</h3><p>${esc(q.objectif)}</p>
         <h3>${icon('book')}À vos côtés</h3>
         <p>${esc(s.pnj.presentation || [s.pnj.nom, s.pnj.caractere, s.pnj.but].join(' · '))}</p>
        </div>
        ${btn('enter', s.tour || s.fin ? 'Retour à la partie' : 'Commencer l’aventure ' + icon('right'), 'primary')}
      </div>
    </article>
  </section>`,
  )
}
function showGame(s) {
  state = s
  selected = ''
  const w = s.config.univers,
    last = s.journal.at(-1),
    r = last.resolution,
    npc = s.pnj
  const narrative = rich(last.recit)
  page(
    'game',
    `<section class="play">
    <div class="gamebar"><span class="saved">${icon('check')} Sauvegarde automatique</span>
      ${btn('intro', 'Prologue', 'secondary')}${btn('journal', icon('book') + ' Journal', 'secondary')}${btn('restart', icon('reload') + ' Recommencer', 'secondary')}</div>
    <div class="layout"><article class="box">
      <div class="banner">${art(w, 'banner')}<div>
      <div class="eyebrow">${worlds[w][0]} · ${s.fin ? 'Épilogue' : 'Acte ' + roman[s.acte - 1] + ' · ' + acts[s.acte - 1]}</div>
      <h1>${esc(s.quete.titre)}</h1></div></div>
      <div class="story">
      <details class="mobileStatus"><summary>${icon('heart')}${s.pv} / ${s.max_pv} PV <span>Voir la mission ▾</span></summary>
        <p>${esc(s.quete.objectif)}</p></details>
      <div class="location">${icon('pin')}${esc(s.lieu)}<small>Tour ${s.tour} / 12</small></div>
      ${
        r
          ? `<details class="verdict"><summary>${esc(r.verdict)} · ${esc(last.choix)}</summary>
      ${r.type === 'soin' || ['Impossible', 'Sans incidence', 'Coup de théâtre'].includes(r.verdict) ? '' : `<p>${r.aptitude} ${r.base} + tactique ${r.tactique} + objet ${r.bonus}${r.piste ? ' + appui ' + r.piste : ''}${r.confiance ? ' + confiance (' + r.confiance + ')' : ''} = ${r.score} · seuil ${r.seuil}</p>`}</details>`
          : ''
      }
      ${last.effets
        .filter((e) => !e.startsWith('Piste du tour'))
        .map((e) => `<div class="effect">${icon('star')}${esc(e)}</div>`)
        .join('')}
      ${s.fin ? `<h2 class="outcome">${s.fin}</h2>` : ''}
      <p class="prose">${narrative}</p>
      ${
        s.fin
          ? `<div class="end">${s.bilan.map((b) => `<p>${b.acquise ? '✓' : '×'} ${esc(b.etape)}</p>`).join('')}
      ${btn('worlds', 'Nouvelle aventure ' + icon('right'), 'primary')}</div>`
          : `
      ${s.menace ? `<div class="encounter">${icon('swords')}Face à ${esc(s.menace.nom)}<small>${esc(s.menace.role)}</small></div>` : ''}
      <div class="prompt">Que faites-vous ?<small>${s.tours_acte === 2 ? 'Dernier tour de l’acte' : 'Tour ' + (s.tours_acte + 1) + ' de l’acte'}</small></div>
      <div id="selection" hidden></div>
      ${s.choix.map((c, i) => btn('pick:' + i, `<b>${'ABC'[i]}</b><span>${esc(c)}</span>${icon('right')}`, 'choice')).join('')}
      <form id="move"><input name="texte" aria-label="Action libre" placeholder="Ou tentez une idée, même farfelue…" required maxlength="400">
      <button title="Jouer cette action" aria-label="Jouer cette action">${icon('send')}</button></form>`
      }
      </div></article>
      <aside>
        <section class="box"><div class="eyebrow">Objectif</div><p>${esc(s.quete.objectif)}</p>
        ${!s.fin ? `<div class="progress" aria-label="Acte ${s.acte} sur 4">${roman.map((label, i) => `<span class="${s.bilan[i] ? (s.bilan[i].acquise ? 'won' : 'lost') : i === s.acte - 1 ? 'active' : ''}">${label}</span>`).join('')}</div>` : ''}</section>
        <section class="box"><h2>${esc(s.config.nom)}</h2><small>${esc(s.profil.metier)} · ${s.config.niveau} · ${s.config.modele === 'qwen3:8b' ? '8B' : '4B'}</small>
        <details class="bio"><summary>Portrait</summary><p>${rich(s.profil.portrait)}</p></details>
        <div class="life">${icon('heart')}${s.pv} / ${s.max_pv} PV<meter value="${s.pv}" max="${s.max_pv}"></meter></div>
        ${bars(s.profil)}<h3>${icon('bag')} Inventaire</h3>
        ${s.inventaire.map((o, i) => `<button data-go="item:${i}" class="item" aria-pressed="false" ${s.fin ? 'disabled' : ''}>${esc(o.nom)}<small>+${o.soin ? o.soin + ' PV · usage unique' : o.bonus + ' ' + o.aptitude}</small></button>`).join('')}
        ${s.fin ? '' : '<small>Sélectionnez un outil pour votre action ou utilisez un soin.</small>'}</section>
        <section class="box"><div class="eyebrow">À vos côtés</div><h2>${esc(npc.nom)}</h2><small>${esc(npc.role || 'Compagnon de route')}</small><p>${esc(npc.caractere)}</p><p><strong>Motivation</strong> · ${esc(npc.but)}</p><small>Confiance · ${npc.relation > 0 ? '+' : ''}${npc.relation}</small></section>
      </aside>
    </div></section>`,
  )
}
function act(texte, objet = selected, option = null) {
  const payload = { tour: state.tour, texte, objet, option }
  return wait('La suite s’écrit…', async () =>
    showGame(await api('parties/' + state.id + '/actions', payload)),
  )
}
function item(i) {
  const obj = state.inventaire[i]
  if (obj.soin) {
    popup(
      'Utiliser ce soin ?',
      `<p>${esc(obj.nom)} restaure jusqu’à ${obj.soin} PV. Cette action consomme un tour et l’objet.</p>${btn('heal:' + i, 'Utiliser', 'primary')}`,
    )
    return
  }
  selected = selected === obj.nom ? '' : obj.nom
  document
    .querySelectorAll('.item')
    .forEach((el, j) => el.setAttribute('aria-pressed', selected === state.inventaire[j].nom))
  $('#selection').hidden = !selected
  $('#selection').innerHTML = btn('item:' + i, esc(selected) + icon('close'), 'secondary')
  if (selected) $('.prompt').scrollIntoView({ block: 'center', behavior: 'smooth' })
}
async function listSaves() {
  saves = await api('parties')
  popup(
    'Mes parties',
    saves.length
      ? saves
          .map((s) =>
            btn(
              'load:' + s.id,
              `
    <div><small>${worlds[s.univers][0]} · ${esc(s.nom)}</small>
    <h3>${esc(s.titre)}</h3><small>${esc(s.fin || 'Tour ' + s.tour)} · ${new Date(s.date).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' })}</small></div>${icon('right')}`,
              'save',
            ),
          )
          .join('')
      : '<p>Votre première aventure sera enregistrée ici après la scène d’ouverture.</p>',
  )
}
function help() {
  popup(
    'Comment jouer',
    `<h3>Inventez votre héros</h3><p>Choisissez un univers et décrivez votre personnage. Le narrateur répartit 20 points entre quatre talents. Vous pouvez générer une autre fiche.</p>
  <h3>Faites avancer l’histoire</h3><p>Chaque acte dure deux ou trois tours. Cherchez une piste, puis exploitez-la à votre manière. Le journal conserve vos choix et leurs conséquences.</p>
  <h3>Improvisez</h3><p>Vous pouvez tenter un plan improbable, inventer un accessoire ou provoquer une rencontre. Une idée peut ouvrir une nouvelle option et vous servir dans un autre acte. Seuls les objets de votre inventaire donnent un bonus d’équipement.</p>
  <h3>Faites face au danger</h3><p>Vous pouvez engager le combat, négocier, esquiver ou inventer une autre solution. Selon votre choix, vous pourrez récupérer du matériel, obtenir un service ou semer la menace.</p>
  <h3>Surmontez les obstacles</h3><p>Votre talent, votre tactique et l’outil sélectionné déterminent votre score sans jet de dé. Le seuil de base est de 4, 5 ou 6 selon la difficulté. À un point du seuil, la réussite est partielle. Les dangers et les incidents peuvent vous coûter des PV.</p>
  <h3>Écrivez votre fin</h3><p>Il faut accomplir au moins deux des trois premières étapes pour accéder à la mission finale. Si vous la réussissez, la victoire est complète avec trois étapes accomplies et partielle avec deux. À zéro PV ou si la mission échoue, la partie est perdue. Chaque tour est sauvegardé automatiquement sur ce Mac.</p>`,
  )
}
document.addEventListener('click', async (e) => {
  const target = e.target.closest('[data-go]')
  if (!target || busy.open) return
  const [key, arg] = target.dataset.go.split(':')
  try {
    const routes = {
      home,
      worlds: chooseWorld,
      create,
      help,
      saves: listSaves,
      status: home,
      close: () => modal.close(),
      hide: () => ($('#alert').hidden = true),
      world: () => {
        config.univers = arg
        create()
      },
      reroll: generate,
      start: () =>
        wait('Le premier chapitre s’écrit…', async () =>
          prologue(await api('parties', { config, profil })),
        ),
      intro: () => prologue(state),
      enter: () => showGame(state),
      load: async () => {
        const s = await api('parties/' + arg)
        if (s.tour === 0 && !s.fin) prologue(s)
        else showGame(s)
      },
      pick: () => act(state.choix[+arg], selected, +arg),
      item: () => item(+arg),
      heal: () => {
        modal.close()
        const soin = state.inventaire[+arg].nom
        return act('Je me soigne avec ' + soin + '.', soin)
      },
      restart: () =>
        popup(
          'Nouvelle aventure ?',
          `<p>Votre partie actuelle restera disponible dans Mes parties.</p>${btn('worlds', 'Recommencer', 'primary')}`,
        ),
      journal: () =>
        popup(
          'Journal de l’aventure',
          state.journal
            .map(
              (j) =>
                `<section class="entry"><div class="eyebrow">${j.tour ? 'Tour ' + j.tour : 'Prologue'} · ${esc(j.lieu)}</div><h3>${esc(j.choix)}</h3><p>${rich(j.recit)}</p><small>${esc(j.effets.join(' · '))}</small></section>`,
            )
            .join(''),
        ),
    }
    await routes[key]?.()
  } catch (err) {
    warn(err.message)
  }
})
document.addEventListener('submit', (e) => {
  e.preventDefault()
  const data = Object.fromEntries(new FormData(e.target))
  if (e.target.id === 'create') {
    if (!data.nom.trim() || !data.description.trim()) return warn('Indiquez un nom et un portrait.')
    Object.assign(config, data)
    generate()
  } else if (e.target.id === 'move' && data.texte.trim()) act(data.texte.trim())
})
home()
