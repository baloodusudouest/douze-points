<script>
  // 1.21 : les zooms de l'ouverture sur le fond de carte en ligne (MapLibre GL + tuiles OpenStreetMap d'OpenFreeMap,
  // sans clé) : la caméra vole vers chaque lieu (jusqu'aux toits, bâtiments en 3D, pour un point « maison » ; la
  // commune sinon), les photos des invités de ce lieu s'allument (même adresse = un seul repère), puis la caméra
  // recule, des traits de lumière partent de chaque lieu et les photos filent vers chez nous.
  // 1.21.1 (demandes de Julien du 11/12/2026, au soir) :
  //   - préchauffage : le composant est monté dès le générique, caché ; la carte passe sur chaque lieu (aux zooms du
  //     vol et à celui de l'arrivée) et sur chez nous, en attendant que les tuiles soient là : plus d'écran noir ;
  //   - fin : quand les photos sont arrivées chez nous, plongée rapide jusqu'à la maison, puis la carte s'efface
  //     (zoom fondu) et OuvertureSoiree fait entrer le 12 avec ses projecteurs.
  // Ultron (constat 7) : sans WebGL, ou sans carte prête au bout de 5 s, `onechec` : OuvertureSoiree passe à ZoomsPlats.
  // 1.24 (demande de Julien du 18/12/2026) : la vue de la France. La carte part du même cadre que la fin des faisceaux
  // (`cadreFrance`, caméra `cameraFrance`) ; quand ses tuiles sont là, `onfrance` (OuvertureSoiree fait alors le fondu
  // enchaîné depuis la carte embarquée) ; puis chaque adresse s'allume en point lumineux pendant VUE_FRANCE, et le
  // premier zoom part (les points s'éteignent).
  // 1.25 (demande de Julien du 18/12/2026) : une fois les invités réunis à la maison, la caméra s'incline et fait un tour
  // complet autour d'elle (`tourner`), les drapeaux de tous les pays de la soirée en couronne autour ; puis la plongée.
  import { onMount, onDestroy, mount, unmount } from 'svelte'
  import maplibregl from 'maplibre-gl'
  import 'maplibre-gl/dist/maplibre-gl.css'
  import PhotoGroupe from './PhotoGroupe.svelte'
  import { dureeZoom, zoomDuLieu, invitesDu, doux, vuesAPrechauffer, capDuLieu, PLONGEE, cameraFrance, allumagePoints,
           FONDU_FRANCE, VUE_FRANCE, cameraTour, couronne, echelleDrapeau, APPROCHE_TOUR, TOUR, toursDe } from './ouverture.js'
  import { urlDrapeau } from './drapeaux.js'
  import { styleCarte } from './satellite.js'

  // `actif` : l'étape des zooms est arrivée (avant : préchauffage, caché)
  let { donnees, maison, cadreFrance = null, actif = false, onetape = () => {}, onfin = () => {}, onechec = () => {},
        onfrance = () => {}, minute = null } = $props()

  let boite = $state()
  let carte = null
  let fini = false, phase = $state('chargement'), fondu = $state(false)
  let pret = false, lance = false
  let prechauffe = $state(0)              // vues préchauffées (pour les tests)
  let prechauffage = null                 // promesse du préchauffage en cours
  let arretPrechauffage = false
  const reperes = []                      // { marqueur, composant, depart: [lon, lat] }
  const points = []                       // 1.24 : les points des adresses sur la vue de la France
  const drapeaux = []                     // 1.25 : la couronne du tour à 360°
  const minuteries = new Set()
  const groupes = donnees.groupes
  const sans = donnees.sans_lieu.map((id) => donnees.invites.find((g) => g.id === id)).filter(Boolean)
  // 1.26 : une minute pile : la durée de chaque zoom et du tour vient du minutage (OuvertureSoiree)
  const duree = minute?.zoom || dureeZoom(groupes.length)
  const dureeTour = minute?.tour || TOUR
  let sauter = null                       // la fonction qui raccourcit l'attente en cours

  const attendre = (ms) => new Promise((ok) => {
    const id = setTimeout(() => { minuteries.delete(id); sauter = null; ok() }, ms)
    minuteries.add(id)
    sauter = () => { clearTimeout(id); minuteries.delete(id); sauter = null; ok() }
  })

  /** La carte a fini de dessiner la vue (tuiles là), ou le délai est passé. */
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

  async function voler(options) {
    if (fini) return
    carte.flyTo({ ...options, essential: true })
    await attendre((options.duration ?? 1000) + 60)
  }

  // ---------------------------------------------------------------- 1.21.1 : préchauffage des tuiles
  // Chaque vue (lieu au zoom d'arrivée et à deux zooms intermédiaires du vol ; chez nous de loin et de tout près) est
  // posée sans animation, puis on attend que la carte soit calme (tuiles chargées, 2,5 s au plus par vue). Les tuiles
  // restent dans le cache de la carte (maxTileCacheSize) et dans celui du navigateur.
  async function prechauffer() {
    for (const vue of vuesAPrechauffer(groupes, maison)) {
      if (fini || arretPrechauffage) break
      carte.jumpTo(vue)
      await calme(2500)
      prechauffe++
    }
    if (!fini) carte.jumpTo(vueFrance())   // la vue de départ des zooms
  }

  /** 1.24 : la vue de la France, au cadre exact de la fin des faisceaux (sinon chez nous de loin, comme en 1.21). */
  function vueFrance() {
    const L = boite?.clientWidth || window.innerWidth || 1920
    return cadreFrance ? cameraFrance(cadreFrance, L) : { center: maison, zoom: 5.2, pitch: 0, bearing: 0 }
  }

  function pointAdresse(lieu) {
    // MapLibre place le marqueur par son `transform` : le dessin animé est dans un enfant
    const el = document.createElement('div')
    el.dataset.pointAdresse = ''
    el.appendChild(document.createElement('div')).className = 'point-adresse'
    const marqueur = new maplibregl.Marker({ element: el, anchor: 'center' }).setLngLat(lieu).addTo(carte)
    points.push({ marqueur, el })
  }

  function eteindrePoints() {
    for (const p of points) p.el.firstChild?.classList.add('s-eteint')
    const id = setTimeout(() => { minuteries.delete(id); for (const p of points.splice(0)) { try { p.marqueur.remove() } catch { /* rien */ } } }, 700)
    minuteries.add(id)
  }

  /** La vue de la France : la carte posée sur le cadre des faisceaux, ses tuiles chargées (1,5 s au plus), le fondu
   * (OuvertureSoiree), puis les adresses s'allument une à une. */
  async function voirLaFrance() {
    carte.jumpTo(vueFrance())
    await calme(1500)
    if (fini) return
    onfrance()
    await attendre(FONDU_FRANCE)
    if (fini || phase !== 'france' || !groupes.length) return
    const quand = allumagePoints(groupes.length)
    groupes.forEach((gr, i) => {
      const id = setTimeout(() => { minuteries.delete(id); if (!fini && phase === 'france') pointAdresse([gr.lieu.lon, gr.lieu.lat]) }, quand[i])
      minuteries.add(id)
    })
    await attendre(VUE_FRANCE)
  }

  async function demarrer() {
    if (lance || fini || !pret || !actif) return
    lance = true
    // le préchauffage a eu le générique et la carte pour finir ; s'il reste des vues, au plus 1,5 s encore
    if (prechauffage) await Promise.race([prechauffage, attendre(1500)])
    arretPrechauffage = true
    if (prechauffage) await Promise.race([prechauffage, attendre(2600)])
    if (fini) return
    if (phase === 'convergence-demandee') { carte.jumpTo(vueFrance()); onfrance(); converger(); return }
    phase = 'france'
    await voirLaFrance()
    if (fini || phase !== 'france') return
    if (!groupes.length) { converger(); return }
    phase = 'zooms'
    jouer()
  }
  $effect(() => { if (actif) demarrer() })

  async function jouer() {
    // les lieux, un par un : 55 % de vol, 45 % de pause sur les photos
    for (let i = 0; i < groupes.length && !fini && phase === 'zooms'; i++) {
      if (i === 0) eteindrePoints()
      const gr = groupes[i]
      const z = zoomDuLieu(gr.lieu)
      await voler({ center: [gr.lieu.lon, gr.lieu.lat], zoom: z.zoom, pitch: z.pitch, bearing: capDuLieu(i),
                    duration: Math.round(duree * 0.55), curve: 1.5 })
      if (fini || phase !== 'zooms') break
      repere(invitesDu(gr, donnees), [gr.lieu.lon, gr.lieu.lat], 120)
      await attendre(Math.round(duree * 0.45))
    }
    if (!fini && phase === 'zooms') await converger()
  }

  async function converger() {
    if (fini || phase === 'convergence' || phase === 'plongee') return
    phase = 'convergence'
    onetape('convergence')
    eteindrePoints()
    // tous les lieux vus (même ceux sautés par la télécommande), chez nous, et les invités sans lieu déjà là
    for (let i = reperes.length; i < groupes.length; i++) repere(invitesDu(groupes[i], donnees), [groupes[i].lieu.lon, groupes[i].lieu.lat], 120)
    const tous = [maison, ...groupes.map((gr) => [gr.lieu.lon, gr.lieu.lat])]
    const b = tous.reduce((acc, p) => acc.extend(p), new maplibregl.LngLatBounds(tous[0], tous[0]))
    carte.fitBounds(b, { padding: { top: 140, bottom: 140, left: 200, right: 200 }, maxZoom: 13, pitch: 0, bearing: 0, duration: 1400 })
    for (const r of reperes) r.el.style.setProperty('--reduit', '1')
    await attendre(1500)
    if (fini) return
    const chez = repere([], maison, 72, { maison: true })
    if (sans.length) repere(sans, maison, 64)
    // les traits de lumière, puis le vol des photos vers le lieu de la soirée
    const lignes = { type: 'FeatureCollection', features: groupes.map((gr) => ({ type: 'Feature', properties: {},
      geometry: { type: 'LineString', coordinates: [[gr.lieu.lon, gr.lieu.lat], maison] } })) }
    try {
      carte.addSource('traces', { type: 'geojson', data: lignes })
      carte.addLayer({ id: 'traces-halo', type: 'line', source: 'traces', paint: { 'line-color': '#e5559f', 'line-width': 9, 'line-blur': 6, 'line-opacity': 0.45 } })
      carte.addLayer({ id: 'traces', type: 'line', source: 'traces', paint: { 'line-color': '#ffd6ea', 'line-width': 2.5, 'line-opacity': 0.95 } })
    } catch { /* style sans calque possible : les photos volent quand même */ }
    const volants = reperes.filter((r) => r !== chez && r.depart !== maison)
    const debut = performance.now(), VOL = 3000
    await new Promise((ok) => {
      const pas = (t) => {
        if (fini) return ok()
        const u = doux(Math.min(1, (t - debut) / VOL))
        for (const r of volants) r.marqueur.setLngLat([r.depart[0] + (maison[0] - r.depart[0]) * u, r.depart[1] + (maison[1] - r.depart[1]) * u])
        if (u < 1) requestAnimationFrame(pas)
        else ok()
      }
      requestAnimationFrame(pas)
      sauter = () => { for (const r of volants) r.marqueur.setLngLat(maison); ok() }
    })
    chez.el.classList.add('arrive')
    await attendre(600)
    await tourner()
    await plonger()
  }

  // 1.25 : le tour à 360° autour de la maison, les drapeaux en couronne
  async function tourner() {
    const pays = (donnees.pays || []).filter((p) => urlDrapeau(p.code))
    if (fini || phase !== 'convergence' || !pays.length) return
    phase = 'tour'
    try { carte.setLayoutProperty('traces', 'visibility', 'none'); carte.setLayoutProperty('traces-halo', 'visibility', 'none') } catch { /* rien */ }
    const L = boite.clientWidth || window.innerWidth, H = boite.clientHeight || window.innerHeight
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
      drapeaux.push({ marqueur, el, dedans, pos })
    })
    let vivant = true
    const tailles = () => {
      if (!vivant || fini) return
      for (const d of drapeaux) {
        const q = carte.project(d.pos)
        d.dedans.style.setProperty('--echelle', echelleDrapeau(q.y, H).toFixed(3))
        d.el.style.zIndex = String(Math.round(q.y))
      }
      requestAnimationFrame(tailles)
    }
    requestAnimationFrame(tailles)
    carte.easeTo({ ...cameraTour(maison, carte.getBearing()), duration: APPROCHE_TOUR, essential: true })
    await attendre(APPROCHE_TOUR + 40)
    if (!fini && phase === 'tour') {
      const b0 = carte.getBearing(), debut = performance.now()
      await new Promise((ok) => {
        const pas = (t) => {
          if (fini || phase !== 'tour') return ok()
          const u = Math.min(1, (t - debut) / dureeTour)
          carte.jumpTo({ bearing: b0 + 360 * toursDe(dureeTour) * doux(u) })
          if (u < 1) requestAnimationFrame(pas)
          else ok()
        }
        requestAnimationFrame(pas)
        sauter = ok
      })
    }
    for (const d of drapeaux) d.dedans.classList.add('s-eteint')
    const id = setTimeout(() => {
      minuteries.delete(id); vivant = false
      for (const d of drapeaux.splice(0)) { try { d.marqueur.remove() } catch { /* rien */ } }
    }, 900)
    minuteries.add(id)
  }

  // 1.21.1 : plongée rapide jusqu'à la maison, puis la carte s'efface (le 12 arrive en zoom fondu)
  async function plonger() {
    if (fini || phase === 'plongee') return
    phase = 'plongee'
    try { carte.setLayoutProperty('traces', 'visibility', 'none'); carte.setLayoutProperty('traces-halo', 'visibility', 'none') } catch { /* rien */ }
    for (const r of reperes) r.el.classList.add('s-efface')
    carte.flyTo({ center: maison, ...PLONGEE, duration: 1700, curve: 1.9, essential: true })
    await attendre(1250)
    fondu = true
    await attendre(650)
    finir()
  }

  function finir() {
    if (fini) return
    fini = true
    onfin()
  }

  /** Télécommande « Passer l'étape » : des zooms à la convergence, de la convergence à la plongée, puis au « 12 ». */
  export function passer() {
    if (phase === 'zooms' || phase === 'chargement' || phase === 'france') {
      const enCours = phase === 'zooms' || phase === 'france'
      if (phase === 'france') onfrance()   // le fondu n'attend plus les tuiles
      phase = 'convergence-demandee'
      carte?.stop()
      sauter?.()
      if (enCours) setTimeout(() => { if (!fini) { phase = 'zooms-passes'; converger() } }, 0)
    } else if (phase === 'convergence' || phase === 'tour') {
      sauter?.()
    } else finir()
  }

  onMount(async () => {
    if (!webgl() || !donnees.tuiles) { onechec(); return }
    const garde = setTimeout(() => { if (!pret && !fini) { fini = true; onechec() } }, 5000)
    minuteries.add(garde)
    // 1.26 : satellite (photos IGN, Sentinel-2, noms des villes) ou dessin (OpenFreeMap), selon Réglages
    const style = await styleCarte(donnees)
    if (fini) return
    if (!style) { clearTimeout(garde); fini = true; onechec(); return }
    try {
      carte = new maplibregl.Map({
        container: boite, style, ...vueFrance(), interactive: false,
        attributionControl: { compact: true }, fadeDuration: 0, maxPitch: 70, maxTileCacheSize: 4000,
        refreshExpiredTiles: false,
      })
    } catch { clearTimeout(garde); onechec(); return }
    carte.on('error', () => { /* une tuile manquée : la caméra continue ; sans style, la garde passe la main */ })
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
    for (const r of reperes) { try { unmount(r.composant); r.marqueur.remove() } catch { /* déjà parti */ } }
    for (const p of points) { try { p.marqueur.remove() } catch { /* déjà parti */ } }
    for (const d of drapeaux) { try { d.marqueur.remove() } catch { /* déjà parti */ } }
    try { carte?.remove() } catch { /* rien */ }
  })
</script>

<div class="zooms fixed inset-0 bg-[#0b0a09]" class:fondu data-zooms="carte" data-phase={phase} data-prechauffe={prechauffe}>
  <!-- MapLibre pose « position: relative » sur son conteneur : la taille est donc écrite ici, en dur -->
  <div bind:this={boite} style="position: absolute; inset: 0; width: 100vw; height: 100vh"></div>
</div>

<style>
  .zooms { transition: opacity 650ms ease-in, transform 650ms ease-in, filter 650ms ease-in; }
  .zooms.fondu { opacity: 0; transform: scale(1.35); filter: brightness(2.2) blur(6px); }
  :global(.maplibregl-marker) { transition: transform 0s; }
  :global(.maplibregl-marker[style*='--reduit'] .groupe) { --t: 72px !important; }
  :global(.maplibregl-marker.arrive .maison) { animation: lueur 1.2s ease-out both; }
  :global(.maplibregl-marker.s-efface) { opacity: 0; transition: opacity 500ms ease; }
  @keyframes lueur { 0% { transform: scale(1); } 40% { transform: scale(1.8); filter: brightness(1.8); } 100% { transform: scale(1.25); } }
  :global(.maplibregl-ctrl-attrib) { opacity: 0.55; font-size: 10px; }
  /* 1.24 : point d'une adresse sur la vue de la France (même dessin que pointAdresse de dessinCarte.js) */
  :global(.point-adresse) {
    position: relative; width: 44px; height: 44px; border-radius: 50%; pointer-events: none;
    background: radial-gradient(circle, #fff0f8 0 5px, rgb(229 85 159 / 0.75) 6px, rgb(229 85 159 / 0) 22px);
    animation: point-allume 400ms ease-out both;
  }
  :global(.point-adresse)::after {
    content: ''; position: absolute; inset: 16px; border-radius: 50%; border: 2.5px solid rgb(229 85 159 / 0.85);
    animation: point-anneau 1100ms ease-out both;
  }
  :global(.point-adresse.s-eteint) { animation: point-eteint 600ms ease forwards; }
  @keyframes point-allume { from { opacity: 0; transform: scale(0.4); } to { opacity: 1; transform: scale(1); } }
  /* 1.25 : un drapeau de la couronne du tour (même dessin que dessinerDrapeau de drapeaux.js, pour le film) */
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
  :global(.drapeau-tour.s-eteint) { animation: point-eteint 500ms ease forwards; }
  @keyframes drapeau-monte { from { opacity: 0; } to { opacity: 1; } }
  @keyframes drapeau-flotte { from { transform: skewY(-3deg) scaleX(0.97); } to { transform: skewY(3deg) scaleX(1); } }
  @keyframes point-eteint { from { opacity: 1; } to { opacity: 0; } }
  @keyframes point-anneau { from { transform: scale(0.3); opacity: 1; } to { transform: scale(2.6); opacity: 0; } }
</style>
