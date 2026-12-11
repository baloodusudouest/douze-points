<script>
  // 1.21 : les zooms de l'ouverture sur le fond de carte en ligne (MapLibre GL + tuiles OpenStreetMap d'OpenFreeMap,
  // sans clé) : la caméra vole vers chaque lieu (jusqu'aux toits, bâtiments en 3D, pour un point « maison » ; la
  // commune sinon), les photos des invités de ce lieu s'allument (même adresse = un seul repère), puis la caméra
  // recule, des traits de lumière partent de chaque lieu et les photos filent vers chez nous.
  // Ultron (constat 7) : chargé à part (import dynamique, préchargé au démarrage de la soirée) ; sans WebGL, ou sans
  // carte prête au bout de 5 s, `onechec` : OuvertureSoiree passe à ZoomsPlats (carte embarquée).
  import { onMount, onDestroy, mount, unmount } from 'svelte'
  import maplibregl from 'maplibre-gl'
  import 'maplibre-gl/dist/maplibre-gl.css'
  import PhotoGroupe from './PhotoGroupe.svelte'
  import { dureeZoom, zoomDuLieu, invitesDu, doux } from './ouverture.js'

  let { donnees, maison, onetape = () => {}, onfin = () => {}, onechec = () => {} } = $props()

  let boite = $state()
  let carte = null
  let fini = false, phase = $state('chargement')
  const reperes = []                 // { marqueur, composant, depart: [lon, lat] }
  const minuteries = new Set()
  const groupes = donnees.groupes
  const sans = donnees.sans_lieu.map((id) => donnees.invites.find((g) => g.id === id)).filter(Boolean)
  const duree = dureeZoom(groupes.length)
  let sauter = null                  // la fonction qui raccourcit l'attente en cours

  const attendre = (ms) => new Promise((ok) => {
    const id = setTimeout(() => { minuteries.delete(id); sauter = null; ok() }, ms)
    minuteries.add(id)
    sauter = () => { clearTimeout(id); minuteries.delete(id); sauter = null; ok() }
  })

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

  async function jouer() {
    // les lieux, un par un : 55 % de vol, 45 % de pause sur les photos
    for (let i = 0; i < groupes.length && !fini && phase === 'zooms'; i++) {
      const gr = groupes[i]
      const z = zoomDuLieu(gr.lieu)
      await voler({ center: [gr.lieu.lon, gr.lieu.lat], zoom: z.zoom, pitch: z.pitch, bearing: (i % 2 ? 1 : -1) * (8 + (i * 7) % 18),
                    duration: Math.round(duree * 0.55), curve: 1.5 })
      if (fini || phase !== 'zooms') break
      repere(invitesDu(gr, donnees), [gr.lieu.lon, gr.lieu.lat], 120)
      await attendre(Math.round(duree * 0.45))
    }
    if (!fini) await converger()
  }

  async function converger() {
    if (fini) return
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
    // les traits de lumière, puis le vol des photos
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
    await attendre(1300)
    finir()
  }

  function finir() {
    if (fini) return
    fini = true
    onfin()
  }

  /** Télécommande « Passer l'étape » : des zooms à la convergence, de la convergence au « 12 ». */
  export function passer() {
    if (phase === 'zooms' || phase === 'chargement') {
      phase = 'convergence-demandee'
      carte?.stop()
      sauter?.()
      if (carte?.loaded()) setTimeout(() => !fini && converger(), 0)
    } else finir()
  }

  onMount(() => {
    if (!webgl() || !donnees.tuiles) { onechec(); return }
    let pret = false
    const garde = setTimeout(() => { if (!pret && !fini) { fini = true; onechec() } }, 5000)
    minuteries.add(garde)
    try {
      carte = new maplibregl.Map({
        container: boite, style: donnees.tuiles, center: [maison[0], maison[1]], zoom: 5.2, pitch: 0, interactive: false,
        attributionControl: { compact: true }, fadeDuration: 0, maxPitch: 70,
      })
    } catch { clearTimeout(garde); onechec(); return }
    carte.on('error', () => { /* une tuile manquée : la caméra continue ; sans style, la garde passe la main */ })
    carte.once('load', () => {
      pret = true
      clearTimeout(garde)
      if (fini) return
      if (phase === 'convergence-demandee') { converger(); return }
      phase = 'zooms'
      if (!groupes.length) converger()
      else jouer()
    })
  })
  onDestroy(() => {
    fini = true
    for (const id of minuteries) clearTimeout(id)
    for (const r of reperes) { try { unmount(r.composant); r.marqueur.remove() } catch { /* déjà parti */ } }
    try { carte?.remove() } catch { /* rien */ }
  })
</script>

<div class="fixed inset-0 bg-[#0b0a09]" data-zooms="carte" data-phase={phase}>
  <!-- MapLibre pose « position: relative » sur son conteneur : la taille est donc écrite ici, en dur -->
  <div bind:this={boite} style="position: absolute; inset: 0; width: 100vw; height: 100vh"></div>
</div>

<style>
  :global(.maplibregl-marker) { transition: transform 0s; }
  :global(.maplibregl-marker[style*='--reduit'] .groupe) { --t: 72px !important; }
  :global(.maplibregl-marker.arrive .maison) { animation: lueur 1.2s ease-out both; }
  @keyframes lueur { 0% { transform: scale(1); } 40% { transform: scale(1.8); filter: brightness(1.8); } 100% { transform: scale(1.25); } }
  :global(.maplibregl-ctrl-attrib) { opacity: 0.55; font-size: 10px; }
</style>
