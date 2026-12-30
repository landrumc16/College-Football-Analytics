/* The College Football Journal preview: favorites, search, sharing, reader measurement (inert) and narration.
   No network requests, cookies or third-party code. */
(() => {
  'use strict'
  const LEXICON = /*LEXICON*/null
  const INDEX = /*INDEX*/null
  const root = document.body.dataset.root || ''
  const $ = (s, el = document) => el.querySelector(s)
  const $$ = (s, el = document) => [...el.querySelectorAll(s)]
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))
  const store = {
    get(k) { try { return localStorage.getItem(k) } catch { return null } },
    set(k, v) { try { localStorage.setItem(k, v) } catch { /* storage is optional */ } },
  }

  /* Reader measurement. Defined, not sent: events are counted in this tab only (sessionStorage) and announced as a
     DOM event, so the preview can be checked without collecting anything. At launch these names join the consented
     analytics in web/src/analytics.ts; nothing here identifies a reader. */
  function measure(name, props = {}) {
    try {
      const key = 'cfj-measure-v1', c = JSON.parse(sessionStorage.getItem(key) || '{}')
      c[name] = (c[name] || 0) + 1
      sessionStorage.setItem(key, JSON.stringify(c))
    } catch { /* optional */ }
    window.dispatchEvent(new CustomEvent('cfj-measure', { detail: { name, ...props } }))
  }
  window.cfjMeasure = measure

  /* Favorite school: the Journal's own choice first, else the app's first favorite (same browser, same origin). */
  const FAV = 'cfj-favorite-v1', APP_FAVORITES = 'cfba-favorites-v1'
  const ALIASES = { 'Miami': 'Miami (FL)' }
  function favorite() {
    const own = store.get(FAV)
    if (own !== null) return own
    try {
      const app = JSON.parse(store.get(APP_FAVORITES) || 'null')
      const first = Array.isArray(app) ? app.find(t => typeof t === 'string' && t.trim()) : null
      return first ? (ALIASES[first] || first) : ''
    } catch { return '' }
  }

  function cardHTML(it) {
    return `<a class="card" href="${root}a/${esc(it.slug)}.html"><span class="kicker">${esc(it.topics[0])} · ${esc(it.schools.join(', '))}</span>` +
      `<h3>${esc(it.title)}</h3><p class="dek">${esc(it.dek)}</p><span class="meta">${esc(it.voice)} · ${it.minutes} min read · ${esc(it.format)}</span></a>`
  }

  function frontPage() {
    const pick = $('#favorite'), list = $('#mine-list'), empty = $('#mine-empty')
    if (!pick) return
    const show = school => {
      const mine = INDEX.filter(it => it.schools.includes(school))
      list.innerHTML = mine.map(cardHTML).join('')
      empty.hidden = !school || mine.length > 0
    }
    const current = favorite()
    if ([...pick.options].some(o => o.value === current)) pick.value = current
    show(pick.value)
    pick.addEventListener('change', () => {
      store.set(FAV, pick.value)
      show(pick.value)
      measure('journal_favorite_set', { has_school: Boolean(pick.value) })
    })
  }

  function searchPage() {
    const q = $('#q'), out = $('#results'), count = $('#search-count')
    if (!q) return
    const weights = [['title', 6], ['schools', 5], ['topics', 3], ['voice', 3], ['dek', 2], ['text', 1]]
    let timer
    const run = () => {
      const terms = q.value.toLowerCase().split(/\s+/).filter(Boolean)
      if (!terms.length) { out.innerHTML = ''; count.textContent = `${INDEX.length} stories. Type to search.`; return }
      const scored = INDEX.map(it => {
        let score = 0
        for (const t of terms) {
          let hit = 0
          for (const [field, w] of weights) {
            const v = Array.isArray(it[field]) ? it[field].join(' ') : it[field]
            if (v.toLowerCase().includes(t)) hit += w
          }
          if (!hit) return { it, score: 0 }
          score += hit
        }
        return { it, score }
      }).filter(r => r.score > 0).sort((a, b) => b.score - a.score)
      out.innerHTML = scored.map(r => cardHTML(r.it)).join('')
      count.textContent = scored.length ? `${scored.length} ${scored.length === 1 ? 'story' : 'stories'}` : 'No stories match. Try a school, a writer or a year.'
      clearTimeout(timer)
      timer = setTimeout(() => measure('journal_search', { results: scored.length }), 800)
      history.replaceState(null, '', `?q=${encodeURIComponent(q.value)}`)
    }
    q.value = new URLSearchParams(location.search).get('q') || ''
    q.addEventListener('input', run)
    run()
  }

  function share() {
    const b = $('.share')
    if (!b) return
    b.addEventListener('click', async () => {
      const url = b.dataset.url, title = b.dataset.title
      try {
        if (navigator.share) await navigator.share({ title, url })
        else { await navigator.clipboard.writeText(url); b.textContent = 'Link copied' }
        measure('journal_share')
      } catch { b.textContent = 'Copy failed' }
    })
  }

  function readership() {
    const wrap = $('.article-wrap'), end = $('.end-marker')
    if (!wrap) return
    const slug = wrap.dataset.slug, started = Date.now()
    const minutes = parseInt(($('.readbar span') || {}).textContent, 10) || 2
    measure('journal_article_viewed', { slug })
    if (!('IntersectionObserver' in window) || !end) return
    let done = false
    new IntersectionObserver(entries => {
      // Completion: the end of the story is on screen after at least a third of its reading time.
      if (!done && entries.some(e => e.isIntersecting) && Date.now() - started > minutes * 20000) {
        done = true
        measure('journal_article_completed', { slug })
      }
    }).observe(end)
  }

  /* Narration with the browser's own speech synthesis (Web Speech API). */
  function spoken(text) {
    let t = text
    for (const e of [...LEXICON.replacements].sort((a, b) => b.text.length - a.text.length)) {
      const word = e.text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
      t = t.replace(new RegExp(`(?<![\\w&])${word}(?![\\w&])`, 'g'), e.say)
    }
    for (const p of LEXICON.patterns) t = t.replace(new RegExp(p.pattern, 'g'), p.say)
    return t
  }

  function chunksOf(el) {
    const copy = el.cloneNode(true)
    copy.querySelectorAll('sup').forEach(s => s.remove())
    const text = copy.textContent.replace(/\s+/g, ' ').trim()
    // Some engines stop long utterances after about 15 seconds; speak a paragraph in sentence groups.
    const sentences = text.match(/[^.!?]+[.!?]+["')\]]*\s*|[^.!?]+$/g) || [text]
    const out = []
    let cur = ''
    for (const s of sentences) {
      if ((cur + s).length > 220 && cur) { out.push(cur.trim()); cur = '' }
      cur += s
    }
    if (cur.trim()) out.push(cur.trim())
    return out
  }

  function narration() {
    const box = $('.listen')
    if (!box) return
    const synth = window.speechSynthesis
    if (!synth || !('SpeechSynthesisUtterance' in window)) return     // controls stay hidden
    box.hidden = false
    const play = $('.play', box), restart = $('.restart', box), speed = $('.speed', box), pick = $('.voice', box)
    const status = $('.listen-status', box)
    const persona = box.dataset.voice, baseRate = parseFloat(box.dataset.rate) || 1, pitch = parseFloat(box.dataset.pitch) || 1
    const VOICE_KEY = 'cfj-voice-v1'
    const blocks = [$('.article-wrap h1'), $('.article-wrap .dek'), ...$$('.story p, .story h2')].filter(Boolean)
    const queue = blocks.flatMap((el, i) => chunksOf(el).map(text => ({ el, i, text: spoken(text) })))
    const paragraphs = $$('.story p').length
    let at = 0, playing = false, generation = 0, started = false

    const ORDER = ['chronicler', 'bard', 'old_sportswriter', 'folklorist', 'strategist', 'investigator']
    const MALE = /\b(Guy|Davis|Christopher|Eric|Roger|Steffan|Andrew|Brian|Tony|Jason|David|Mark|Alex|Fred|Aaron|Evan|Nathan|Tom|Reed|Ralph)\b/
    function voices() { return synth.getVoices().filter(v => /^en(-|_|$)/i.test(v.lang)) }
    function fillVoices() {
      const list = voices()
      if (!list.length) { $('.voice-pick', box).hidden = true; return }
      $('.voice-pick', box).hidden = false
      let saved = {}
      try { saved = JSON.parse(store.get(VOICE_KEY) || '{}') } catch { /* ignore */ }
      // Casting rule (owner, 2026-12-30): the six writers are mature American men. Browsers do not report a voice's
      // gender, so American English voices whose names are known male device voices rank first, then other American
      // voices, then on-device voices. Each writer gets a different default where the device offers several.
      const score = v => (MALE.test(v.name) ? 4 : 0) + (/en[-_]US/i.test(v.lang) ? 2 : 0) + (v.localService ? 1 : 0)
      const ranked = [...list].sort((a, b) => (score(b) - score(a)) || a.name.localeCompare(b.name))
      const top = ranked.filter(v => score(v) === score(ranked[0]))  // never rotate into a lower tier
      const fallback = top[ORDER.indexOf(persona) % top.length]
      const chosen = list.find(v => v.voiceURI === saved[persona]) || fallback
      pick.innerHTML = list.map(v => `<option value="${esc(v.voiceURI)}"${v === chosen ? ' selected' : ''}>${esc(v.name)} (${esc(v.lang)})</option>`).join('')
    }
    fillVoices()
    synth.addEventListener?.('voiceschanged', fillVoices)

    const mark = item => { $$('.speaking').forEach(e => e.classList.remove('speaking')); if (item) item.el.classList.add('speaking') }
    function say() {
      if (!playing) return
      if (at >= queue.length) {
        playing = false; at = 0; mark(null)
        play.textContent = 'Listen again'; play.setAttribute('aria-pressed', 'false')
        status.textContent = 'Finished.'
        measure('journal_listen_completed', { voice: persona })
        return
      }
      const item = queue[at], mine = ++generation
      const u = new SpeechSynthesisUtterance(item.text)
      const voice = voices().find(v => v.voiceURI === pick.value)
      if (voice) { u.voice = voice; u.lang = voice.lang } else u.lang = 'en-US'
      u.rate = Math.min(2, baseRate * parseFloat(speed.value || '1'))
      u.pitch = pitch
      u.onend = () => { if (mine === generation && playing) { at++; say() } }
      u.onerror = e => {
        if (mine !== generation) return
        if (e.error === 'interrupted' || e.error === 'canceled') return
        playing = false; play.textContent = 'Listen'; play.setAttribute('aria-pressed', 'false')
        status.textContent = 'This device could not read the story aloud.'
      }
      mark(item)
      const p = blocks.indexOf(item.el) - 1
      status.textContent = p >= 1 ? `Reading paragraph ${Math.min(p, paragraphs)} of ${paragraphs}` : 'Reading the headline'
      synth.speak(u)
    }
    function start() {
      playing = true; synth.cancel()
      play.textContent = 'Pause'; play.setAttribute('aria-pressed', 'true')
      if (!started) { started = true; measure('journal_listen_started', { voice: persona }) }
      say()
    }
    function stop(message) {
      playing = false; generation++; synth.cancel()
      play.textContent = 'Resume'; play.setAttribute('aria-pressed', 'false')
      status.textContent = message
    }
    play.addEventListener('click', () => playing ? stop('Paused. Resume continues from this paragraph.') : start())
    restart.addEventListener('click', () => { at = 0; start() })
    speed.addEventListener('change', () => { if (playing) start() })
    pick.addEventListener('change', () => {
      let saved = {}
      try { saved = JSON.parse(store.get(VOICE_KEY) || '{}') } catch { /* ignore */ }
      saved[persona] = pick.value
      store.set(VOICE_KEY, JSON.stringify(saved))
      if (playing) start()
    })
    // Leaving the page stops speech; some phones also stop it when the screen locks (documented limitation).
    window.addEventListener('pagehide', () => { playing = false; synth.cancel() })
  }

  frontPage(); searchPage(); share(); readership(); narration()
})()
