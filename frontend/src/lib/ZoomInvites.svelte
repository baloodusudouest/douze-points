<script>
  // 1.21 : les zooms de l'ouverture sur le fond de carte en ligne (MapLibre GL, sans clé).
  // 1.21.1 : préchauffage des tuiles pendant le générique ; sans WebGL, ou sans carte prête au bout de 5 s, `onechec`.
  // 1.27 (choix du propriétaire du 18/12/2026, « La Terre la nuit ») : la carte prend le relais du globe sur la vue exacte de
  // la France (`camFrance`), en nuit (Réglages › Fond de carte : satellite assombri ou dessin inversé), et suit le
  // déroulé d'une minute (`d`, lib/ouverture.js : deroule) sur l'horloge de l'ouverture :
  //   - (Réglages › Zooms un par un) la caméra vole vers chaque maison, les photos s'allument ;
  //   - toutes les maisons à l'écran, les visages des invités chez eux ;
  //   - les faisceaux filent vers la maison, les visages avec ;
  //   - le tour : la caméra s'incline et tourne autour de la maison, les drapeaux des pays en couronne, les visages en
  //     cercle intérieur ;
  //   - tout se mêle en particules et forme le 12 doré (lib/douze12.js), qui reste posé ; puis `onfin` (mode d'emploi).
  import { onMount, onDestroy, mount, unmount } from 'svelte'
  import maplibregl from 'maplibre-gl'
  import 'maplibre-gl/dist/maplibre-gl.css'
  import PhotoGroupe from './PhotoGroupe.svelte'
  import { zoomDuLieu, invitesDu, doux, vuesAPrechauffer, capDuLieu, cameraTour, couronne, echelleDrapeau, NUIT,
           cercleVisages, rvb } from './ouverture.js'
  import { urlDrapeau } from './drapeaux.js'
  import { styleCarte, nuitDe } from './satellite.js'
  import { dessinerMelange, dessinerDouze } from './douze12.js'

  // `actif` : l'étape des zooms est arrivée (avant : préchauffage, caché)
  let { donnees, maison, camFrance, d, horloge, zoomsMaisons = false, actif = false, onetape = () => {}, onfin = () => {},
        onechec = () => {}, onfrance = () => {} } = $props()

  let boite = $state(), dessus = $state()
  let carte = null
  let fini = false, phase = $state('chargement')
  let pret = false, lance = false
  let prechauffe = $state(0)              // vues préchauffées (pour les tests)
  let prechauffage = null
  let arretPrechauffage = false
  const reperes = []                      // { marqueur, composant, depart: [lon, lat], el }
  const drapeaux = []                     // la couronne du tour
  const visages = []                      // le cercle intérieur du tour
  const minuteries = new Set()
  // svelte-ignore state_referenced_locally
  const groupes = donnees.groupes
  // svelte-ignore state_referenced_locally
  const sans = donnees.sans_lieu.map((id) => donnees.invites.find((g) => g.id === id)).filter(Boolean)
  // svelte-ignore state_referenced_locally
  const nuit = nuitDe(donnees.fond_carte)
  let sauter = null

  const attendre = (ms) => new Promise((ok) => {
    const id = setTimeout(() => { minuteries.delete(id); sauter = null; ok() }, Math.max(0, ms))
    minuteries.add(id)
    sauter = () => { clearTimeout(id); minuteries.delete(id); sauter = null; ok() }
  })
  /** Attendre que l'horloge de l'ouverture arrive à `ms`. */
  const jusqua = (ms) => attendre(ms - horloge.temps())

  function calme(ms) {
    return new Promise((ok) => {
      let fait = false
      const fin = () => { if (!fait) { fait = true; clearTimeout(id); carte?.off('idle', fin); ok() } }
      const id = setTimeout(fin, ms)
      minuteries.add(id)
      carte.once('idle', fin)
    })
  }

  function webgl() {
    try {
      const c = document.createElement('canvas')
      return !!(c.getContext('webgl2') || c.getContext('webgl'))
    } catch { return false }
  }

  function repere(invites, lieu, taille, options = {}) {
    const el = document.createElement('div')
    const composant = mount(PhotoGroupe, { target: el, props: { invites, taille, ...options } })
    const marqueur = new maplibregl.Marker({ element: el, anchor: 'center' }).setLngLat(lieu).addTo(carte)
    const r = { marqueur, composant, depart: lieu, el }
    reperes.push(r)
    return r
  }
  function retirer(r) { try { unmount(r.composant); r.marqueur.remove() } catch { /* déjà parti */ } }

  async function prechauffer() {
    for (const vue of vuesAPrechauffer(groupes, maison)) {
      if (fini || arretPrechauffage) break
      carte.jumpTo(vue)
      await calme(2500)
      prechauffe++
    }
    if (!fini) carte.jumpTo(camFrance)
  }

  async function demarrer() {
    if (lance || fini || !pret || !actif) return
    lance = true
    // 1.27 : l'horloge tourne : le préchauffage s'arrête là (la vue en cours finit, 0,8 s au plus)
    arretPrechauffage = true
    if (prechauffage) await Promise.race([prechauffage, attendre(800)])
    if (fini) return
    // la vue de la France, au cadre exact de la fin du globe ; le fondu enchaîné part quand les tuiles sont là
    phase = 'france'
    carte.jumpTo(camFrance)
    await calme(1000)
    if (fini) return
    onfrance()
    if (zoomsMaisons && d.zooms.fin > d.zooms.debut) await zooms()
    await maisons()
    await faisceaux()
    await tourner()
    await melange()
    finir()
  }
  $effect(() => { if (actif) demarrer() })

  // Réglages › Zooms un par un : vers chaque maison, les photos s'allument
  async function zooms() {
    phase = 'zooms'
    for (let i = 0; i < groupes.length && !fini; i++) {
      const t0 = d.zooms.debut + i * d.parZoom
      if (horloge.temps() >= t0 + d.parZoom) continue     // passé par la télécommande
      await jusqua(t0)
      const gr = groupes[i], z = zoomDuLieu(gr.lieu)
      const vol = Math.max(300, Math.round(d.parZoom * 0.55) - Math.max(0, horloge.temps() - t0))
      carte.flyTo({ center: [gr.lieu.lon, gr.lieu.lat], zoom: z.zoom, pitch: z.pitch, bearing: capDuLieu(i), duration: vol, curve: 1.5, essential: true })
      await attendre(vol + 40)
      if (fini || horloge.temps() >= d.zooms.fin) break
      if (!reperes.some((r) => r.gr === gr)) repere(invitesDu(gr, donnees), [gr.lieu.lon, gr.lieu.lat], 120).gr = gr
    }
  }

  // toutes les maisons à l'écran, les visages chez eux
  async function maisons() {
    if (fini) return
    await jusqua(d.maisons.debut)
    if (fini) return
    phase = 'maisons'
    onetape('convergence')
    const tous = [maison, ...groupes.map((gr) => [gr.lieu.lon, gr.lieu.lat])]
    const b = tous.reduce((acc, p) => acc.extend(p), new maplibregl.LngLatBounds(tous[0], tous[0]))
    carte.stop()
    carte.fitBounds(b, { padding: { top: 150, bottom: 150, left: 220, right: 220 }, maxZoom: 13, pitch: 0, bearing: 0, duration: 1500 })
    for (const r of reperes) r.el.style.setProperty('--reduit', '1')
    await attendre(1500)
    if (fini) return
    repere([], maison, 72, { maison: true }).chez = true
    if (sans.length) Object.assign(repere(sans, maison, 64), { chez: true, sans: true })
    const ecart = Math.min(500, 2000 / Math.max(1, groupes.length))
    for (let i = 0; i < groupes.length && !fini; i++) {
      const gr = groupes[i]
      if (!reperes.some((r) => r.gr === gr)) {
        const r = repere(invitesDu(gr, donnees), [gr.lieu.lon, gr.lieu.lat], 84)
        r.gr = gr
      }
      if (horloge.temps() < d.faisceaux.debut) await attendre(ecart)
    }
  }

  // les faisceaux filent vers la maison, les visages avec
  async function faisceaux() {
    if (fini) return
    await jusqua(d.faisceaux.debut)
    if (fini) return
    phase = 'faisceaux'
    const lignes = { type: 'FeatureCollection', features: groupes.map((gr) => ({ type: 'Feature', properties: {},
      geometry: { type: 'LineString', coordinates: [[gr.lieu.lon, gr.lieu.lat], maison] } })) }
    try {
      carte.addSource('traces', { type: 'geojson', data: lignes, lineMetrics: true })
      const degrade = (k) => ['interpolate', ['linear'], ['line-progress'], 0, 'rgba(229, 85, 159, 0)', Math.max(0.001, k), '#e5559f', Math.min(1, k + 0.001), 'rgba(229, 85, 159, 0)']
      carte.addLayer({ id: 'traces-halo', type: 'line', source: 'traces', paint: { 'line-width': 10, 'line-blur': 6, 'line-opacity': 0.5, 'line-gradient': degrade(0.001) } })
      carte.addLayer({ id: 'traces', type: 'line', source: 'traces', paint: { 'line-width': 3, 'line-gradient': degrade(0.001) } })
      const debut = performance.now()
      await new Promise((ok) => {
        const pas = (t) => {
          if (fini) return ok()
          const k = Math.min(1, (t - debut) / NUIT.traits)
          const g = ['interpolate', ['linear'], ['line-progress'], 0, 'rgba(255, 214, 234, 0.2)', Math.max(0.001, k), '#ffd6ea', Math.min(1, k + 0.001), 'rgba(229, 85, 159, 0)']
          try { carte.setPaintProperty('traces', 'line-gradient', g); carte.setPaintProperty('traces-halo', 'line-gradient', g) } catch { /* rien */ }
          if (k < 1) requestAnimationFrame(pas)
          else ok()
        }
        requestAnimationFrame(pas)
        sauter = ok
      })
    } catch { /* style sans calque possible : les photos volent quand même */ }
    if (fini) return
    const volants = reperes.filter((r) => !r.chez)
    const duree = Math.max(400, d.faisceaux.fin - 300 - horloge.temps())
    const debut = performance.now()
    await new Promise((ok) => {
      const pas = (t) => {
        if (fini) return ok()
        const u = doux(Math.min(1, (t - debut) / duree))
        for (const r of volants) r.marqueur.setLngLat([r.depart[0] + (maison[0] - r.depart[0]) * u, r.depart[1] + (maison[1] - r.depart[1]) * u])
        if (u < 1) requestAnimationFrame(pas)
        else ok()
      }
      requestAnimationFrame(pas)
      sauter = () => { for (const r of volants) r.marqueur.setLngLat(maison); ok() }
    })
    reperes.find((r) => r.chez)?.el.classList.add('arrive')
  }

  // le tour : drapeaux en couronne, visages en cercle intérieur
  function vivre(H) {
    const pas = () => {
      if (fini) return
      for (const o of [...drapeaux, ...visages]) {
        const q = carte.project(o.pos)
        o.q = [q.x, q.y]
        o.dedans.style.setProperty('--echelle', echelleDrapeau(q.y, H).toFixed(3))
        o.el.style.zIndex = String(Math.round(q.y))
      }
      requestAnimationFrame(pas)
    }
    requestAnimationFrame(pas)
  }

  async function tourner() {
    if (fini || d.tour.fin <= d.tour.debut) return
    await jusqua(d.tour.debut)
    if (fini) return
    phase = 'tour'
    try { carte.setLayoutProperty('traces', 'visibility', 'none'); carte.setLayoutProperty('traces-halo', 'visibility', 'none') } catch { /* rien */ }
    const L = boite.clientWidth || window.innerWidth, H = boite.clientHeight || window.innerHeight
    // les groupes arrivés à la maison laissent la place au cercle des visages
    for (const r of reperes.filter((x) => !x.chez || x.sans)) { r.el.classList.add('s-efface') }
    const pays = (donnees.pays || []).filter((p) => urlDrapeau(p.code))
    couronne(maison, pays.length, L).forEach((pos, i) => {
      const el = document.createElement('div')
      el.dataset.drapeauTour = pays[i].code
      const dedans = el.appendChild(document.createElement('div'))
      dedans.className = 'drapeau-tour'
      dedans.style.animationDelay = `${Math.round((i / pays.length) * 500)}ms`
      dedans.appendChild(document.createElement('span')).className = 'mat'
      const img = dedans.appendChild(document.createElement('img'))
      img.src = urlDrapeau(pays[i].code); img.alt = ''
      const marqueur = new maplibregl.Marker({ element: el, anchor: 'bottom', pitchAlignment: 'viewport', rotationAlignment: 'viewport' })
        .setLngLat(pos).addTo(carte)
      drapeaux.push({ marqueur, el, dedans, pos, couleurs: (pays[i].couleurs ?? []).map(rvb) })
    })
    const invites = [...groupes.flatMap((gr) => invitesDu(gr, donnees)), ...sans]
    cercleVisages(maison, invites.length, L).forEach((pos, i) => {
      const el = document.createElement('div')
      el.dataset.visageTour = ''
      const dedans = el.appendChild(document.createElement('div'))
      dedans.className = 'visage-tour'
      const composant = mount(PhotoGroupe, { target: dedans, props: { invites: [invites[i]], taille: 64, noms: false } })
      const marqueur = new maplibregl.Marker({ element: el, anchor: 'bottom', pitchAlignment: 'viewport', rotationAlignment: 'viewport' })
        .setLngLat(pos).addTo(carte)
      visages.push({ marqueur, el, dedans, pos, composant, couleurs: [invites[i]?.jury ? '#e8c26a' : '#c9ccd2', '#e5559f'] })
    })
    vivre(H)
    carte.easeTo({ ...cameraTour(maison, carte.getBearing()), duration: NUIT.approche, essential: true })
    await attendre(NUIT.approche + 40)
    if (fini) return
    // la caméra tourne jusqu'à la fin du 12 (le mélange part des drapeaux et des visages en mouvement)
    const b0 = carte.getBearing(), debut = performance.now(), duree = Math.max(1000, d.melange.fin - horloge.temps())
    const tour = () => {
      if (fini) return
      const u = Math.min(1, (performance.now() - debut) / duree)
      carte.jumpTo({ bearing: b0 + 360 * doux(u) })
      if (u < 1) requestAnimationFrame(tour)
    }
    requestAnimationFrame(tour)
  }

  // tout se mêle et forme le 12 doré
  async function melange() {
    if (fini) return
    await jusqua(d.melange.debut)
    if (fini) return
    phase = 'douze'
    onetape('douze')
    const g = dessus.getContext('2d')
    const L = dessus.clientWidth, H = dessus.clientHeight
    const r = Math.min(window.devicePixelRatio || 1, 2)
    dessus.width = Math.round(L * r); dessus.height = Math.round(H * r)
    const sources = [...drapeaux, ...visages].filter((o) => o.q)
    const departs = []
    for (const o of sources) {
      for (let j = 0; j < 14; j++) departs.push({ dx: (j % 4) * 5 - 8, dy: -40 - Math.floor(j / 4) * 5, o, couleur: o.couleurs[j % o.couleurs.length] })
    }
    if (!departs.length) { const m = carte.project(maison); departs.push({ dx: 0, dy: 0, o: { q: [m.x, m.y] }, couleur: '#e5559f' }) }
    for (const o of [...drapeaux, ...visages]) o.dedans.classList.add('s-eteint')
    for (const rr of reperes) rr.el.classList.add('s-efface')
    const taille = 230 * (L / 1920) * 1.6
    await new Promise((ok) => {
      const pas = () => {
        if (fini) return ok()
        const t = horloge.temps() - d.melange.debut
        g.setTransform(r, 0, 0, r, 0, 0)
        g.clearRect(0, 0, L, H)
        g.fillStyle = `rgba(2, 3, 10, ${0.75 * Math.min(1, t / 600)})`
        g.fillRect(0, 0, L, H)
        dessinerMelange(g, departs.map((p) => ({ x: p.o.q[0] + p.dx, y: p.o.q[1] + p.dy, couleur: p.couleur })), Math.min(1, t / 2400), L / 2, H * 0.47, taille)
        dessinerDouze(g, L / 2, H * 0.47, taille, Math.min(1, Math.max(0, (t - 2000) / 800)))
        if (horloge.temps() < d.melange.fin) requestAnimationFrame(pas)
        else ok()
      }
      requestAnimationFrame(pas)
      sauter = ok
    })
  }

  function finir() {
    if (fini) return
    fini = true
    onfin()
  }

  /** Télécommande « Passer l'étape » : l'horloge saute au repère suivant (maisons, faisceaux, tour, 12, fin). */
  export function passer() {
    const t = horloge.temps()
    if (phase === 'chargement') { onfrance(); finir(); return }
    const suivant = [d.maisons.debut, d.faisceaux.debut, d.tour.debut, d.melange.debut, d.melange.fin].find((x) => x > t + 50)
    if (suivant === undefined) { finir(); return }
    if (phase === 'france') onfrance()
    horloge.avancerA(suivant)
    carte?.stop()
    sauter?.()
  }

  onMount(async () => {
    if (!webgl() || !donnees.tuiles) { onechec(); return }
    const garde = setTimeout(() => { if (!pret && !fini) { fini = true; onechec() } }, 5000)
    minuteries.add(garde)
    const style = await styleCarte(donnees)
    if (fini) return
    if (!style) { clearTimeout(garde); fini = true; onechec(); return }
    try {
      carte = new maplibregl.Map({
        container: boite, style, ...camFrance, interactive: false,
        attributionControl: { compact: true }, fadeDuration: 0, maxPitch: 70, maxTileCacheSize: 4000,
        refreshExpiredTiles: false,
      })
    } catch { clearTimeout(garde); onechec(); return }
    carte.on('error', () => { /* une tuile manquée : la caméra continue */ })
    carte.once('load', () => {
      pret = true
      clearTimeout(garde)
      if (fini) return
      prechauffage = prechauffer()
      demarrer()
    })
  })
  onDestroy(() => {
    fini = true
    for (const id of minuteries) clearTimeout(id)
    for (const r of reperes) retirer(r)
    for (const v of visages) { try { unmount(v.composant); v.marqueur.remove() } catch { /* déjà parti */ } }
    for (const dr of drapeaux) { try { dr.marqueur.remove() } catch { /* déjà parti */ } }
    try { carte?.remove() } catch { /* rien */ }
  })
</script>

<div class="zooms fixed inset-0 bg-[#01020a]" data-zooms="carte" data-phase={phase} data-prechauffe={prechauffe} data-nuit={donnees.fond_carte === 'dessin' ? 'dessin' : 'satellite'}>
  <!-- MapLibre pose « position: relative » sur son conteneur : la taille est donc écrite ici, en dur -->
  <div bind:this={boite} style="position: absolute; inset: 0; width: 100vw; height: 100vh; filter: {nuit.filtre}"></div>
  <div class="voile-nuit" style="background: {nuit.voile}"></div>
  <canvas bind:this={dessus} class="dessus" data-douze-final></canvas>
</div>

<style>
  .voile-nuit { position: absolute; inset: 0; pointer-events: none; mix-blend-mode: multiply; }
  .dessus { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 2; }
  :global(.maplibregl-marker) { transition: transform 0s; }
  :global(.maplibregl-marker[style*='--reduit'] .groupe) { --t: 72px !important; }
  :global(.maplibregl-marker.arrive .maison) { animation: lueur 1.2s ease-out both; }
  :global(.maplibregl-marker.s-efface > *) { opacity: 0; transition: opacity 500ms ease; }   /* MapLibre écrit l'opacité du marqueur lui-même */
  @keyframes lueur { 0% { transform: scale(1); } 40% { transform: scale(1.8); filter: brightness(1.8); } 100% { transform: scale(1.25); } }
  :global(.maplibregl-ctrl-attrib) { opacity: 0.55; font-size: 10px; }
  /* un drapeau de la couronne du tour (même dessin que dessinerDrapeau de drapeaux.js, pour le film) */
  :global(.drapeau-tour) {
    position: relative; width: 76px; height: 118px; transform-origin: 0 100%;
    transform: scale(var(--echelle, 1)); animation: drapeau-monte 600ms ease-out both; pointer-events: none;
  }
  :global(.drapeau-tour .mat) {
    position: absolute; left: 0; bottom: 0; width: 3.2px; height: 118px; margin-left: -1.6px; border-radius: 2px;
    background: rgb(235 230 225 / 0.95); box-shadow: 0 0 0 1px rgb(0 0 0 / 0.25);
  }
  :global(.drapeau-tour .mat)::before {
    content: ''; position: absolute; top: -4px; left: -2.6px; width: 8.4px; height: 8.4px; border-radius: 50%; background: #f3d27a;
  }
  :global(.drapeau-tour img) {
    position: absolute; left: 0; top: 3px; width: 76px; height: 57px; border-radius: 2px; object-fit: cover;
    box-shadow: 0 4px 12px rgb(0 0 0 / 0.45); animation: drapeau-flotte 2.4s ease-in-out infinite alternate;
    transform-origin: 0 50%;
  }
  /* 1.27 : un visage du cercle intérieur */
  :global(.visage-tour) {
    transform-origin: 50% 100%; transform: scale(var(--echelle, 1)); animation: drapeau-monte 600ms ease-out both;
    pointer-events: none; padding-bottom: 6px;
  }
  :global(.drapeau-tour.s-eteint), :global(.visage-tour.s-eteint) { animation: eteint 500ms ease forwards; }
  @keyframes drapeau-monte { from { opacity: 0; } to { opacity: 1; } }
  @keyframes drapeau-flotte { from { transform: skewY(-3deg) scaleX(0.97); } to { transform: skewY(3deg) scaleX(1); } }
  @keyframes eteint { from { opacity: 1; } to { opacity: 0; } }
</style>
