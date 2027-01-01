<script>
  import { Button } from '$lib/components/ui/button/index.js'
  // 1.31 (demandes du propriétaire du 19/12/2026) : Réglages › « Calage de l'hymne » (#/habillage/calage). On écoute l'hymne
  // déposé, on tape le rythme (Espace ou le gros bouton : chaque tape pose un repère, 8 tapes donnent le tempo et la
  // grille des temps et des mesures), on fait glisser les écrans sur la frise (aimantés sur les tapes, les temps ou les
  // mesures), un aperçu montre l'écran en cours. « Enregistrer » garde les repères (réglage `hymne_reperes`) : l'hymne
  // et le film les prennent ; « Revenir aux repères de l'appli » les efface. Les raccords de la musique (mesures du
  // fichier) ne bougent pas : seuls les écrans suivent le calage (lib/hymne.js, `appliquerReperes`).
  // Les tapes restent dans ce navigateur seulement (localStorage), jamais sur le serveur.
  // 1.41 (demande du propriétaire du 23/12/2026) : la même page cale le dévoilement (`sorte="devoilement"`,
  // #/habillage/calage-devoilement, réglage `devoilement_reperes`) : ses écrans, son fichier, ses repères ; ni défilé ni coups.
  // 1.76 (demande du propriétaire du 01/01/2027) : et l'arrivée d'un invité (`sorte="sachet"`, #/habillage/calage-sachet, réglage
  // `ouverture_reperes`, son « ouverture ») ; « Voir l'arrivée » la joue avec les repères à l'écran, même pas encore enregistrés.
  import { onMount, onDestroy, tick, untrack } from 'svelte'
  import { api } from '$lib/api.js'
  import { HYMNE_BASE, reperesDeBase } from '$lib/hymne.js'
  import { PAR_EMISSION, nomEmission } from '$lib/emissions.js'
  import { SACHET } from '$lib/sachet.js'
  import Sachet from '$lib/Sachet.svelte'

  // 1.75 : `emission` (#/habillage/calage_demi1…) : le fichier et le calage de cette émission ; vide : ceux du repli
  let { sorte = 'hymne', emission = '' } = $props()
  const deHymne = untrack(() => sorte) === 'hymne'
  const SUITE = untrack(() => (emission ? '_' + emission : ''))
  const deSachet = untrack(() => sorte) === 'sachet'
  const PAGE = deHymne ? 'calage' : deSachet ? 'calage-sachet' : 'calage-devoilement'
  const REPLI = deHymne ? 'hymne_reperes' : deSachet ? 'ouverture_reperes' : 'devoilement_reperes'
  const SON = (deHymne ? 'hymne' : deSachet ? 'ouverture' : 'devoilement') + SUITE, REGLAGE = REPLI + SUITE
  const ECRANS = deSachet ? [
    ['Le sachet', [['dechire', 'Le sachet se déchire', '#7aa2e3'], ['sort', 'La carte sort', '#e5559f']]],
    ['La carte', [['visage', 'Le visage apparaît', '#e9b949'], ['envol', "Le cœur s'envole", '#9a6bff'], ['pose', 'Il se pose', '#5ccf8b']]],
  ] : !deHymne ? [
    ['Les votes', [['stop', 'Stop voting', '#e5559f'], ['jury', 'Points du jury', '#7aa2e3'], ['public', 'Points du public', '#e5559f']]],
    ['Le dernier pays', [['revelation', 'Révélation (compte à rebours)', '#ddd3e6'], ['remontee', 'Remontée du dernier pays', '#9a6bff'], ['victoire', 'Vainqueur', '#e9b949']]],
    ['Fin', [['podium', 'Podium', '#5ccf8b'], ['fin', 'Jumeaux de vote', '#a79f94']]],
  ] : [
    ['Ouverture', [['cesoir', '« Ce soir »', '#ddd3e6'], ['titre', 'Nom de la soirée', '#e5559f'], ['impact', 'Drapeau du pays hôte', '#5ccf8b'],
                   ['montee', 'Logo de la soirée', '#9a6bff'], ['competition', 'En compétition ce soir', '#e5559f'], ['drop', 'Défilé des pays', '#e9b949']]],
    ['Défilé et invités', [['finDefile', 'Fin du défilé · « Les invités »', '#e9b949'], ['cartes', 'Cartes des invités : début', '#4fb3ff'],
                   ['finCartes', 'Cartes des invités : fin', '#4fb3ff'], ['ensemble', 'Tous ensemble (apéro)', '#5ccf8b']]],
    ['Fin', [['noir', 'Noir', '#a79f94'], ['accord', 'Le 12 (accord)', '#e9b949'], ['sting', 'Dernier coup', '#e5559f']]],
  ]
  const NOMS = Object.fromEntries(ECRANS.flatMap(([, l]) => l.map(([k, n, c]) => [k, { n, c }])))
  const ORDRE = !deHymne ? ECRANS.flatMap(([, l]) => l.map(([k]) => k)) : ['cesoir', 'titre', 'impact', 'montee', 'competition', 'drop', 'finDefile', 'cartes', 'finCartes', 'ensemble', 'noir', 'accord', 'sting']
  const CLE_TAPES = deHymne ? 'douze-points-calage-tapes' + SUITE : `douze-points-calage-tapes-${deSachet ? 'sachet' : 'devoilement'}` + SUITE
  let baseDevoilement = {}             // les repères de l'appli, donnés par le serveur
  let duRepli = null, decalage = 0     // 1.75 : une émission part du calage du repli, décalage de l'hymne compris
  const deAppli = () => (deHymne ? reperesDeBase() : deSachet ? { coups: [], ...SACHET } : { stop: 0, coups: [], ...baseDevoilement })
  function deBase() {
    const b = { ...deAppli(), ...duRepli }, d = (x) => Math.max(0, x + decalage)
    return decalage ? Object.fromEntries(Object.entries(b).map(([k, v]) => [k, Array.isArray(v) ? v.map(d) : d(v)])) : b
  }
  const deplacable = (k) => k !== 'stop'          // « Stop voting » ouvre toujours la musique
  const MESURES = HYMNE_BASE.mesures

  let message = $state('')
  let enregistre = $state(true)       // les repères à l'écran sont ceux enregistrés
  let calees = $state(false)          // des repères calés sont enregistrés (sinon : ceux de l'appli)
  let pret = $state(false)
  let sansHymne = $state(false)
  let racine
  let arrivee = $state.raw(null)       // 1.76 : l'arrivée jouée en grand ({ reperes }), ou null
  let lesMesures = $state([])          // débuts (ms) des mesures du défilé, rendus par {#each}
  let enMesure = $state(-1)            // la mesure en cours de lecture
  const gestes = {}                    // les gestes de la page (jouer, ici, écouter), posés au montage

  let nettoyer = () => {}
  onDestroy(() => nettoyer())

  onMount(async () => {
    scrollTo(0, 0)
    const el = (i) => racine.querySelector('#' + i)
    let r = deBase()
    try {
      const rep = await api.get('/api/reglages')
      const reg = rep.reglages ?? rep
      baseDevoilement = rep.reperes_devoilement ?? {}
      if (SUITE) { if (reg[REPLI]) duRepli = JSON.parse(reg[REPLI]); if (deHymne) decalage = reg.hymne_decalage_ms ?? 0 }
      r = deBase()
      if (reg[REGLAGE]) { r = { ...deAppli(), ...JSON.parse(reg[REGLAGE]) }; calees = true }
    } catch { /* les repères de l'appli */ }
    const etat = { ecrans: Object.fromEntries(ORDRE.map((k) => [k, r[k]])), coups: [...r.coups], tapes: [], origine: null }
    try { etat.tapes = JSON.parse(localStorage.getItem(CLE_TAPES)) || [] } catch { /* stockage fermé */ }
    const garderTapes = () => { try { localStorage.setItem(CLE_TAPES, JSON.stringify(etat.tapes)) } catch { /* rien */ } }
    const change = () => { enregistre = false; message = '' }

    // ---------------------------------------------------------- audio (le fichier déposé)
    let ctx, tampon, source = null, debut = 0, position = 0, lecture = false, vitesse = 1, image = 0
    try {
      const rep = await fetch(`/api/sons/${SON}`, { credentials: 'same-origin' })
      if (!rep.ok) throw new Error('absent')
      ctx = new AudioContext()
      tampon = await ctx.decodeAudioData(await rep.arrayBuffer())
    } catch { sansHymne = true }
    const maintenant = () => (lecture ? position + (ctx.currentTime - debut) * vitesse : position)
    function jouer(depuis = position) {
      if (!tampon) return
      ctx.resume()
      arreter(true)
      position = Math.max(0, Math.min(depuis, tampon.duration - 0.01))
      source = ctx.createBufferSource(); source.buffer = tampon; source.playbackRate.value = vitesse
      source.connect(ctx.destination); source.start(0, position); debut = ctx.currentTime; lecture = true
      source.onended = () => { if (lecture && maintenant() >= tampon.duration - 0.05) { lecture = false; position = 0; el('lire').textContent = '▶ Lecture'; maj() } }
      el('lire').textContent = '❚❚ Pause'
    }
    function arreter(garder = false) {
      if (lecture) position = maintenant()
      if (source) { source.onended = null; try { source.stop() } catch { /* déjà */ } source = null }
      lecture = false; el('lire').textContent = '▶ Lecture'
      if (!garder) maj()
    }
    const aller = (t) => { t = Math.max(0, Math.min(t, tampon ? tampon.duration : 0)); lecture ? jouer(t) : ((position = t), maj()) }
    el('lire').onclick = () => (lecture ? arreter() : jouer())
    el('recul').onclick = () => aller(maintenant() - 2)
    el('avance').onclick = () => aller(maintenant() + 2)
    el('vitesse').onchange = (e) => { const t = maintenant(); vitesse = +e.target.value; if (lecture) jouer(t) }

    // ---------------------------------------------------------- tapes et tempo
    let tempo = null
    function taper() {
      if (!lecture) return
      etat.tapes.push(Math.round((maintenant() - ((+el('reaction').value || 0) / 1000) * vitesse) * 1000))
      etat.tapes.sort((a, b) => a - b)
      flash(0.5); calculerTempo(); garderTapes(); dessiner()
    }
    el('taper').onpointerdown = (e) => { e.preventDefault(); taper() }
    const clavier = (e) => {
      if (e.target.matches('input,select,textarea')) return
      if (e.code === 'Space') { e.preventDefault(); taper() } else if (e.key === 'Enter' && e.target === document.body) { e.preventDefault(); lecture ? arreter() : jouer() }
    }
    addEventListener('keydown', clavier)
    el('annulerTape').onclick = () => { etat.tapes.pop(); calculerTempo(); garderTapes(); dessiner() }
    el('effacerTapes').onclick = () => { etat.tapes = []; calculerTempo(); garderTapes(); dessiner() }
    function calculerTempo() {
      const t = etat.tapes
      tempo = null
      if (t.length >= 8) {
        const iv = t.slice(1).map((x, i) => x - t[i]).filter((d) => d > 180 && d < 1500).sort((a, b) => a - b)
        if (iv.length >= 5) {
          const med = iv[iv.length >> 1]
          const n = [0]; for (let i = 1; i < t.length; i++) n.push(n[i - 1] + Math.max(1, Math.round((t[i] - t[i - 1]) / med)))
          const mx = n.reduce((a, b) => a + b) / n.length, my = t.reduce((a, b) => a + b) / t.length
          let sxy = 0, sxx = 0; n.forEach((x, i) => { sxy += (x - mx) * (t[i] - my); sxx += (x - mx) ** 2 })
          const periode = sxx ? sxy / sxx : med
          tempo = { periode, origine: my - periode * mx }
        }
      }
      el('bpm').textContent = tempo ? `${(60000 / tempo.periode).toFixed(1)} BPM` : '—'
      el('tempoTexte').textContent = tempo ? `Un temps = ${tempo.periode.toFixed(0)} ms, une mesure = ${(tempo.periode * 4).toFixed(0)} ms (${t.length} tapes).`
        : `Tape au moins 8 coups réguliers pendant la lecture, un par temps : le tempo et la grille se calculent seuls. ${t.length} tape(s).`
      const o = origine(); el('origine').value = o != null ? (o / 1000).toFixed(2) : ''
    }
    const origine = () => etat.origine ?? (tempo ? tempo.origine : null)
    el('origine').onchange = (e) => { etat.origine = e.target.value === '' ? null : Math.round(+e.target.value * 1000); calculerTempo(); dessiner() }
    el('origineDrop').onclick = () => { etat.origine = etat.ecrans[deHymne ? 'drop' : deSachet ? 'sort' : 'jury']; calculerTempo(); dessiner() }
    el('voirGrille').onchange = () => dessiner()
    if (deHymne) el('coupsDepuisTapes').onclick = () => {
      const c = etat.tapes.filter((x) => x < etat.ecrans.titre + 80)
      if (!c.length) { message = 'Aucune tape avant le nom de la soirée.'; return }
      etat.coups = c; if (Math.abs(c.at(-1) - etat.ecrans.titre) > 80) etat.coups.push(etat.ecrans.titre)
      etat.ecrans.cesoir = etat.coups[0]; change(); liste(); dessiner()
    }

    // ---------------------------------------------------------- frise
    const piste = el('piste'), onde = el('onde'), frise = el('frise')
    const pps = () => +el('zoom').value
    const x = (ms) => (ms / 1000) * pps()
    const mesure = () => (etat.ecrans.finDefile - etat.ecrans.drop) / MESURES
    function dessiner() {
      if (!tampon) return
      const L = Math.ceil(tampon.duration * pps()), H = 150, dpr = Math.min(devicePixelRatio || 1, 2)
      piste.style.width = L + 'px'
      onde.width = L * dpr; onde.height = H * dpr; onde.style.width = L + 'px'; onde.style.height = H + 'px'
      const g = onde.getContext('2d'); g.scale(dpr, dpr)
      const d = tampon.getChannelData(0), pas = d.length / L
      g.fillStyle = '#e5559f55'
      for (let i = 0; i < L; i++) {
        let m = 0; const a = Math.floor(i * pas), b = Math.floor((i + 1) * pas)
        for (let j = a; j < b; j += 8) { const v = Math.abs(d[j]); if (v > m) m = v }
        const h = Math.max(1, m * H * 0.95); g.fillRect(i, (H - h) / 2, 1, h)
      }
      const o = origine()
      if (el('voirGrille').checked && o != null && tempo) {
        for (let k = Math.ceil(-o / tempo.periode); o + k * tempo.periode < tampon.duration * 1000; k++) {
          const mes = ((k % 4) + 4) % 4 === 0
          g.fillStyle = mes ? '#ffffffaa' : '#ffffff30'; g.fillRect(x(o + k * tempo.periode), 0, mes ? 1.5 : 1, H)
        }
      }
      g.fillStyle = '#e9b94988'; g.font = '11px Inter, sans-serif'
      if (deHymne) for (let i = 0; i <= MESURES; i++) {
        const xx = x(etat.ecrans.drop + i * mesure()); g.fillRect(xx, H - 14, 1, 14)
        if (i < MESURES) g.fillText(String(i + 1), xx + 3, H - 3)
      }
      g.fillStyle = '#e9b949'; for (const t of etat.tapes) g.fillRect(x(t) - 1, 0, 2, 22)
      g.fillStyle = '#ddd3e6'; for (const c of etat.coups) { g.beginPath(); g.arc(x(c), 30, 3, 0, 7); g.fill() }
      placer()
    }
    el('zoom').oninput = () => { const t = maintenant(); dessiner(); frise.scrollLeft = x(t * 1000) - frise.clientWidth / 2 }
    const drapeaux = {}
    ORDRE.forEach((k, i) => {
      const d = document.createElement('div'); d.className = 'drapeau'; d.dataset.k = k
      d.style.setProperty('--c', NOMS[k].c); d.style.setProperty('--y', 4 + (i % 2) * 24 + 'px')
      const s = document.createElement('span'); s.textContent = NOMS[k].n; d.append(s)
      if (deplacable(k)) d.onpointerdown = (e) => glisser(e, k)
      piste.append(d); drapeaux[k] = d
    })
    function placer() { for (const [k, d] of Object.entries(drapeaux)) d.style.left = x(etat.ecrans[k]) + 'px' }
    function aimanter(ms) {
      const mode = el('aimant').value, rayon = (12 / pps()) * 1000
      let cibles = []
      if (mode === 'tapes') cibles = etat.tapes
      else if ((mode === 'temps' || mode === 'mesures') && tempo && origine() != null) {
        const p = tempo.periode * (mode === 'mesures' ? 4 : 1); cibles = [origine() + Math.round((ms - origine()) / p) * p]
      }
      let best = ms, ecart = rayon
      for (const c of cibles) { const e = Math.abs(c - ms); if (e < ecart) { ecart = e; best = c } }
      return Math.round(best)
    }
    function glisser(e, k) {
      e.preventDefault(); e.stopPropagation()
      const d = drapeaux[k]; d.setPointerCapture(e.pointerId); d.classList.add('actif')
      d.onpointermove = (ev) => {
        const r = piste.getBoundingClientRect()
        etat.ecrans[k] = Math.max(0, aimanter(((ev.clientX - r.left) / pps()) * 1000))
        if (k === 'cesoir') etat.coups[0] = etat.ecrans.cesoir
        placer(); ligne(k); maj(); change()
      }
      d.onpointerup = () => { d.onpointermove = null; d.classList.remove('actif'); dessiner(); mesures() }
    }
    piste.onpointerdown = (e) => { if (!e.target.closest('.drapeau')) { const r = piste.getBoundingClientRect(); aller((e.clientX - r.left) / pps()) } }

    // ---------------------------------------------------------- défilé, liste
    function mesures() {
      if (!deHymne) return
      const m = mesure()
      el('mesureMs').textContent = `une mesure à l'écran = ${m.toFixed(0)} ms` + (tempo ? ` · tapée : ${(tempo.periode * 4).toFixed(0)} ms` : '')
      lesMesures = Array.from({ length: MESURES }, (_, i) => etat.ecrans.drop + i * m)
    }
    function liste() {
      ORDRE.forEach(ligne)
      if (deHymne) el('coupsTexte').textContent = etat.coups.map((c) => (c / 1000).toFixed(2)).join(' · ') + ' s'
    }
    function ligne(k) { const i = el('cal-' + k); if (i && document.activeElement !== i) i.value = (etat.ecrans[k] / 1000).toFixed(2) }
    gestes.saisie = (e) => {
      const k = e.target.dataset.k
      if (k) { etat.ecrans[k] = Math.max(0, Math.round(+e.target.value * 1000)); if (k === 'cesoir') etat.coups[0] = etat.ecrans.cesoir; change(); dessiner(); mesures() }
    }
    gestes.ici = (k) => { etat.ecrans[k] = aimanter(maintenant() * 1000); if (k === 'cesoir') etat.coups[0] = etat.ecrans.cesoir; ligne(k); change(); dessiner(); mesures() }
    gestes.ecouter = (k) => jouer(etat.ecrans[k] / 1000 - 1.5)
    gestes.mesure = (t) => jouer(t / 1000 - 0.3)

    // ---------------------------------------------------------- aperçu
    let dernier = null, dernierTemps = -1
    function maj() {
      const ms = maintenant() * 1000
      let k = null
      for (const c of ORDRE) if (ms >= etat.ecrans[c] && (k == null || etat.ecrans[c] >= etat.ecrans[k])) k = c
      let nom = k ? NOMS[k].n : deSachet ? 'La bande de sachets' : 'Avant « Ce soir »', sous = ''
      if (k === 'pose') sous = '« Bienvenue », puis retour à l\'accueil'
      else if (k === 'public') sous = "Son temps est partagé entre les pays (tous sauf le dernier)"
      else if (k === 'revelation') sous = 'Compte à rebours de 6 s, puis les pays en lice'
      else if (k === 'fin') sous = "Musique d'attente"
      if (k === 'drop') { const i = Math.floor((ms - etat.ecrans.drop) / mesure()); if (i < MESURES) { nom = `Pays ${i + 1} / ${MESURES}`; sous = 'Défilé des pays' } }
      else if (k === 'cartes') { const t = (etat.ecrans.finCartes - etat.ecrans.cartes) / 48; sous = `Temps ${Math.min(48, Math.floor((ms - etat.ecrans.cartes) / t) + 1)} / 48` }
      else if (k === 'accord') sous = '12 · points, la soirée · bords aux couleurs des drapeaux'
      el('ecranNom').textContent = nom; el('ecranSous').textContent = sous
      if (k !== dernier && lecture) flash(0.35)
      dernier = k
      const o = origine()
      if (tempo && o != null) {
        const n = Math.floor((ms - o) / tempo.periode)
        if (n !== dernierTemps) { dernierTemps = n; racine.querySelectorAll('.points i').forEach((p, i) => p.classList.toggle('on', ((n % 4) + 4) % 4 === i)) }
      }
      el('temps').textContent = `${Math.floor(ms / 60000)}:${((ms % 60000) / 1000).toFixed(2).padStart(5, '0')}`
      el('tete').style.left = x(ms) + 'px'
      enMesure = lesMesures.findIndex((t) => ms >= t && ms < t + mesure())
      if (lecture && el('suivre').checked) { const px = x(ms); if (px < frise.scrollLeft + 40 || px > frise.scrollLeft + frise.clientWidth - 80) frise.scrollLeft = px - 80 }
    }
    function flash(f) { const e = el('flash'); e.style.transition = 'none'; e.style.opacity = f; requestAnimationFrame(() => { e.style.transition = 'opacity .35s'; e.style.opacity = 0 }) }
    const boucle = () => { if (lecture) maj(); image = requestAnimationFrame(boucle) }
    image = requestAnimationFrame(boucle)

    // ---------------------------------------------------------- enregistrer
    el('enregistrer').onclick = async () => {
      try {
        const { stop: _, ...ecrans } = etat.ecrans
        await api.put('/api/reglages', { [REGLAGE]: deHymne ? { ...etat.ecrans, coups: etat.coups } : ecrans })
        enregistre = true; calees = true
        message = deHymne ? 'Repères enregistrés : l\'hymne les prend ; le film est à refaire.' : deSachet ? 'Repères enregistrés : la prochaine arrivée les prend.' : 'Repères enregistrés : le prochain dévoilement les prend.'
      } catch (x) { message = x.message }
    }
    el('appli').onclick = async () => {
      try {
        await api.put('/api/reglages', { [REGLAGE]: '' })
        const b = deBase(); ORDRE.forEach((k) => (etat.ecrans[k] = b[k])); etat.coups = [...b.coups]
        enregistre = true; calees = false; message = SUITE ? 'Calage du repli repris (tes tapes sont gardées).' : 'Repères de l\'appli remis (tes tapes sont gardées).'; liste(); dessiner(); mesures(); maj()
      } catch (x) { message = x.message }
    }
    el('copier').onclick = async () => {
      try { await navigator.clipboard.writeText(JSON.stringify({ ...etat.ecrans, coups: etat.coups, tempo_bpm: tempo ? +(60000 / tempo.periode).toFixed(2) : null })); message = 'Repères copiés.' }
      catch { message = 'Copie refusée par le navigateur.' }
    }

    if (deSachet) el('voirArrivee').onclick = async () => {
      vitesse = 1; el('vitesse').value = '1'
      arrivee = null; await tick()
      arrivee = { reperes: Object.fromEntries(ORDRE.map((c) => [c, etat.ecrans[c]])) }
      jouer(0)
    }
    gestes.finArrivee = () => { arrivee = null; arreter() }

    nettoyer = () => { removeEventListener('keydown', clavier); cancelAnimationFrame(image); arreter(true); try { ctx?.close() } catch { /* rien */ } }
    calculerTempo(); liste(); mesures(); dessiner(); maj(); pret = true
  })
</script>

<div bind:this={racine} class="calage" data-calage>
  <div class="mb-4 flex flex-wrap items-center gap-3">
    <a href="#/habillage?emission={emission || 'repli'}" class="retour" data-retour-reglages>← Revenir au déroulé</a>
    <h1 class="mr-auto text-grand font-light tracking-tight">{deHymne ? "Calage de l'hymne" : deSachet ? 'Calage du sachet' : 'Calage du dévoilement'}{emission ? ` · ${nomEmission(emission)}` : ''}</h1>
    <span class="text-secondaire text-muted-foreground" data-calage-etat>{calees ? 'Repères calés enregistrés' : SUITE ? 'Calage du repli' : 'Repères de l\'appli'}{enregistre ? '' : ' · modifiés, pas encore enregistrés'}</span>
  </div>
  <nav class="mb-4 flex flex-wrap gap-2" aria-label="Le fichier à caler" data-calage-emissions>
    {#each [{ cle: '', nom: 'Repli' }, ...PAR_EMISSION] as e (e.cle)}
      <a class="retour" href="#/habillage/{PAGE}{e.cle ? '_' + e.cle : ''}" aria-current={e.cle === emission ? 'page' : undefined}>{e.nom}</a>
    {/each}
  </nav>
  {#if sansHymne && emission}
    <p class="rounded-xl border px-3 py-2 text-secondaire" role="status" data-calage-sans-fichier>Pas de fichier propre à cette émission : elle joue le repli, avec son calage. Rien à faire ici tant que tu n'en déposes pas un dans Réglages › Habillage des émissions.</p>
  {:else if sansHymne}
    <p class="rounded-xl border border-destructive/60 px-3 py-2 text-secondaire" role="alert">{deHymne ? "Aucun hymne déposé : dépose le son « Hymne d'ouverture »" : deSachet ? "Aucun fichier déposé : le sachet de l'appli suit déjà l'animation. Pour caler ta musique, dépose le son « Ouverture du sachet »" : 'Aucune musique déposée : dépose le son « Dévoilement »'} dans Réglages › Habillage des émissions, puis reviens ici.</p>
  {/if}
  <p class="mb-3 text-secondaire text-muted-foreground">Lecture, puis Espace (ou TAPE) sur chaque temps : 8 tapes donnent le tempo et la grille. Fais glisser les écrans sur la frise (ou tape leur temps), écoute, puis Enregistrer. {deHymne ? 'La musique ne change jamais : seuls les écrans bougent.' : deSachet ? "La musique ne change jamais : c'est l'animation qui ralentit ou accélère entre deux repères. Le visage apparaît au moins 1,5 s après la sortie de la carte." : 'Les écrans se suivent dans cet ordre ; la remontée commence au moins 6,5 s après la révélation.'}</p>

  <section class="ecran" aria-live="off">
    <div><div id="ecranNom" class="nom-ecran">{pret ? '' : 'Chargement…'}</div><div id="ecranSous" class="sous"></div></div>
    <div class="points" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
    <div id="flash" class="flash"></div><span id="temps" class="temps">0:00.00</span>
  </section>

  <div class="transport">
    <Button variant="outline" class="plein" id="lire">▶ Lecture</Button>
    {#if deSachet}<Button variant="outline" id="voirArrivee" disabled={sansHymne} data-voir-arrivee>Voir l'arrivée</Button>{/if}
    <Button variant="outline" id="recul">−2 s</Button>
    <Button variant="outline" id="avance">+2 s</Button>
    <label>Vitesse <select id="vitesse"><option value="0.5">0,5×</option><option value="0.75">0,75×</option><option value="1" selected>1×</option></select></label>
    <Button variant="outline" id="taper" class="taper">TAPE</Button>
    <Button variant="outline" id="annulerTape">Annuler la tape</Button>
    <Button variant="outline" id="effacerTapes">Effacer les tapes</Button>
    <label title="Ton temps de réaction, retiré de chaque tape">Réaction <input type="number" id="reaction" value="60" step="10"> ms</label>
  </div>

  <div id="frise" class="frise"><div id="piste" class="piste"><canvas id="onde"></canvas><div id="tete" class="tete"></div></div></div>
  <div class="reglages-frise">
    <label>Zoom <input type="range" id="zoom" min="20" max="400" value={deSachet ? 110 : 60}></label>
    <label>Aimanter sur <select id="aimant"><option value="non">rien</option><option value="tapes" selected>les tapes</option><option value="temps">les temps</option><option value="mesures">les mesures</option></select></label>
    <label><input type="checkbox" id="suivre" checked> Suivre la lecture</label>
  </div>

  <div class="grille2">
    <section class="carte">
      <h2>Tempo mesuré</h2>
      <p class="chiffre" id="bpm">—</p>
      <p class="petit" id="tempoTexte"></p>
      <div class="ligne"><span class="nom">Grille</span><label class="petit"><input type="checkbox" id="voirGrille" checked> visible</label>
        <label class="petit">1er temps à <input type="number" id="origine" step="0.01"> s</label><Button variant="outline" id="origineDrop">{deHymne ? '= le défilé' : deSachet ? '= la carte sort' : '= le jury'}</Button></div>
      {#if deHymne}<div class="ligne"><span class="nom">Coups de « Ce soir »</span><span class="petit" id="coupsTexte"></span><Button variant="outline" id="coupsDepuisTapes">Prendre les tapes avant le nom</Button></div>{/if}
    </section>
    {#if deHymne}
    <section class="carte">
      <h2>Le défilé, mesure par mesure</h2>
      <p class="petit">{MESURES} mesures, partagées entre les pays de la soirée. <span id="mesureMs"></span></p>
      <div id="mesures" class="mesures" aria-label="Mesures du défilé">
        {#each lesMesures as t, i (i)}
          <Button variant="outline" size="sm" data-t={t} class={['mesure', i === enMesure && 'en']} onclick={() => gestes.mesure(t)}>{i + 1}<br>{(t / 1000).toFixed(2)}</Button>
        {/each}
      </div>
    </section>
    {/if}
  </div>

  <section class="carte mt-4">
    <h2>{deSachet ? 'Les moments' : 'Les écrans'}</h2>
    <div id="liste" onchange={(e) => gestes.saisie?.(e)}>
      {#each ECRANS as [groupe, l] (groupe)}
        <p class="groupe">{groupe}</p>
        {#each l as [k, n, c] (k)}
          <div class="ligne" style="--c:{c}"><span class="nom"><i></i>{n}</span>
            <input type="number" step="0.01" id="cal-{k}" data-k={k} disabled={!pret || !deplacable(k)} aria-label="{n}, en secondes"> <span class="petit">s</span>
            <Button variant="outline" size="sm" data-ici={k} disabled={!pret || !deplacable(k)} onclick={() => gestes.ici(k)}>Ici</Button><Button variant="outline" size="sm" data-ecouter={k} onclick={() => gestes.ecouter(k)}>Écouter</Button></div>
        {/each}
      {/each}
    </div>
  </section>

  <div class="mt-4 flex flex-wrap items-center gap-2">
    <Button variant="outline" class="plein" id="enregistrer" data-enregistrer-calage>Enregistrer les repères</Button>
    <Button variant="outline" id="appli">{SUITE ? 'Reprendre le calage du repli' : "Revenir aux repères de l'appli"}</Button>
    <Button variant="outline" id="copier">Copier les repères</Button>
    <a href="#/habillage" class="retour">Revenir au déroulé</a>
  </div>
  {#if message}<p class="mt-2 text-secondaire text-muted-foreground" role="status" data-calage-message>{message}</p>{/if}
</div>

{#if arrivee}
  <!-- l'animation de la télé, avec la musique de la page ; un toucher l'arrête -->
  <div class="fixed inset-0 z-40 bg-[#12060f]" data-arrivee-calage>
    <Sachet cartes={[{ id: 'essai', prenom: 'Camille', jury: true, portrait: null }]} reperes={arrivee.reperes} muet onfini={() => gestes.finArrivee()} />
    <div class="fixed bottom-4 left-4 z-50"><Button variant="outline" onclick={() => gestes.finArrivee()} data-arreter-arrivee>Arrêter</Button></div>
  </div>
{/if}

<style>
  .calage :global(button), .calage select, .calage :global(input[type=number]) { min-height: 2.5rem; border: 1px solid var(--border); background: var(--card); border-radius: .6rem; padding: 0 .8rem; font-size: 1rem; }
  .calage :global(input[type=number]) { width: 6rem; background: var(--background); padding: 0 .5rem; }
  .calage :global(button.plein) { background: var(--primary); border-color: var(--primary); color: var(--primary-foreground); font-weight: 600; }
  .retour[aria-current] { border-color: var(--app); color: var(--app-texte); }
  .retour { display: inline-flex; min-height: 2.5rem; align-items: center; border: 1px solid var(--border); border-radius: .6rem; padding: 0 .8rem; font-size: .9rem; }
  .ecran { position: relative; height: clamp(170px, 30vh, 280px); border-radius: 1rem; background: radial-gradient(ellipse at 50% 40%, #2a1260, #06040c 75%);
    display: grid; place-items: center; text-align: center; overflow: hidden; color: #f2ece2; }
  .nom-ecran { font-size: clamp(26px, 5.5vw, 60px); font-weight: 800; line-height: 1.05; padding: 0 1rem; }
  .sous { font-size: clamp(14px, 2vw, 20px); color: #ddd3e6; margin-top: .5rem; }
  .flash { position: absolute; inset: 0; background: #fff; opacity: 0; pointer-events: none; }
  .temps { position: absolute; left: .9rem; bottom: .6rem; font-variant-numeric: tabular-nums; font-size: .9rem; color: #ddd3e6; }
  .points { position: absolute; top: .75rem; left: 50%; transform: translateX(-50%); display: flex; gap: .5rem; }
  .points i { width: .75rem; height: .75rem; border-radius: 50%; background: #ffffff30; }
  .points :global(i.on) { background: #e9b949; }
  .transport { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; margin: .75rem 0; }
  .transport label, .reglages-frise label { display: flex; align-items: center; gap: .4rem; font-size: .9rem; }
  .calage :global(button.taper) { min-height: 3.5rem; min-width: 8.5rem; font-size: 1.1rem; font-weight: 800; background: #e9b949; border-color: #e9b949; color: #1b1814; touch-action: manipulation; }
  .frise { position: relative; overflow-x: auto; border: 1px solid var(--border); border-radius: .75rem; background: var(--card); user-select: none; -webkit-user-select: none; }
  .piste { position: relative; height: 250px; }
  .piste canvas { position: absolute; left: 0; top: 58px; height: 150px; }
  .piste :global(.drapeau) { position: absolute; top: 0; bottom: 0; width: 0; border-left: 2px solid var(--c); cursor: ew-resize; touch-action: none; }
  .piste :global(.drapeau span) { position: absolute; left: -1px; top: var(--y); background: var(--c); color: #0b0a09; font-size: 12px; font-weight: 600; white-space: nowrap; padding: 2px 6px; border-radius: 0 6px 6px 0; }
  .piste :global(.drapeau.actif span) { outline: 2px solid var(--foreground); }
  .tete { position: absolute; top: 0; bottom: 0; width: 2px; background: #fff; pointer-events: none; box-shadow: 0 0 6px #fff; }
  .reglages-frise { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem 1rem; margin: .5rem 0 1rem; }
  .grille2 { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1rem; }
  @media (max-width: 800px) { .grille2 { grid-template-columns: minmax(0, 1fr); } }
  .carte { background: var(--card); border: 1px solid var(--border); border-radius: 1rem; padding: 1rem; }
  .carte h2 { font-size: 1.1rem; font-weight: 600; margin-bottom: .5rem; }
  .chiffre { font-size: 2rem; font-weight: 800; font-variant-numeric: tabular-nums; }
  .petit, .calage .petit { font-size: .8rem; color: var(--muted-foreground); }
  .calage .ligne { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem; padding: .4rem 0; border-top: 1px solid var(--border); }
  .calage :global(.ligne .nom) { flex: 1 1 10rem; display: flex; align-items: center; gap: .5rem; font-size: .95rem; }
  .calage :global(.ligne .nom i) { width: .75rem; height: .75rem; border-radius: 3px; background: var(--c); flex: none; }
  .calage .groupe { font-size: .8rem; color: var(--muted-foreground); margin: .6rem 0 .1rem; font-weight: 600; }
  .mesures { display: grid; grid-template-columns: repeat(auto-fill, minmax(4rem, 1fr)); gap: .25rem; margin-top: .5rem; }
  .mesures :global(button) { min-height: 2.75rem; padding: 2px; font-size: .75rem; line-height: 1.2; font-variant-numeric: tabular-nums; }
  .mesures :global(button.en) { background: var(--primary); border-color: var(--primary); color: var(--primary-foreground); }
</style>
