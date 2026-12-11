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
  import { onMount, onDestroy, mount, unmount } from 'svelte'
  import maplibregl from 'maplibre-gl'
  import 'maplibre-gl/dist/maplibre-gl.css'
  import PhotoGroupe from './PhotoGroupe.svelte'
  import { dureeZoom, zoomDuLieu, invitesDu, doux, vuesAPrechauffer, capDuLieu, PLONGEE } from './ouverture.js'

  // `actif` : l'étape des zooms est arrivée (avant : préchauffage, caché)
  let { donnees, maison, actif = false, onetape = () => {}, onfin = () => {}, onechec = () => {} } = $props()

  let boite = $state()
  let carte = null
  let fini = false, phase = $state('chargement'), fondu = $state(false)
  let pret = false, lance = false
  let prechauffe = $state(0)              // vues préchauffées (pour les tests)
  let prechauffage = null                 // promesse du préchauffage en cours
  let arretPrechauffage = false
  const reperes = []                      // { marqueur, composant, depart: [lon, lat] }
  const minuteries = new Set()
  const groupes = donnees.groupes
  const sans = donnees.sans_lieu.map((id) => donnees.invites.find((g) => g.id === id)).filter(Boolean)
  const duree = dureeZoom(groupes.length)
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
    if (!fini) carte.jumpTo({ center: maison, zoom: 5.2, pitch: 0, bearing: 0 })   // la vue de départ des zooms
  }

  async function demarrer() {
    if (lance || fini || !pret || !actif) return
    lance = true
    // le préchauffage a eu le générique et la carte pour finir ; s'il reste des vues, au plus 1,5 s encore
    if (prechauffage) await Promise.race([prechauffage, attendre(1500)])
    arretPrechauffage = true
    if (prechauffage) await Promise.race([prechauffage, attendre(2600)])
    if (fini) return
    carte.jumpTo({ center: maison, zoom: 5.2, pitch: 0, bearing: 0 })
    if (phase === 'convergence-demandee' || !groupes.length) { converger(); return }
    phase = 'zooms'
    jouer()
  }
  $effect(() => { if (actif) demarrer() })

  async function jouer() {
    // les lieux, un par un : 55 % de vol, 45 % de pause sur les photos
    for (let i = 0; i < groupes.length && !fini && phase === 'zooms'; i++) {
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
    await attendre(900)
    await plonger()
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
    if (phase === 'zooms' || phase === 'chargement') {
      const enCours = phase === 'zooms'
      phase = 'convergence-demandee'
      carte?.stop()
      sauter?.()
      if (enCours) setTimeout(() => { if (!fini) { phase = 'zooms-passes'; converger() } }, 0)
    } else if (phase === 'convergence') {
      sauter?.()
    } else finir()
  }

  onMount(() => {
    if (!webgl() || !donnees.tuiles) { onechec(); return }
    const garde = setTimeout(() => { if (!pret && !fini) { fini = true; onechec() } }, 5000)
    minuteries.add(garde)
    try {
      carte = new maplibregl.Map({
        container: boite, style: donnees.tuiles, center: [maison[0], maison[1]], zoom: 5.2, pitch: 0, interactive: false,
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
</style>
