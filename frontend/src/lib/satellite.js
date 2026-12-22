// 1.26 (demande du propriétaire du 18/12/2026) : l'ouverture en vraies images, au choix dans Réglages (« satellite » par
// défaut, ou « dessin »).
// - Carte en ligne (vue de la France, zooms, tour, film) : un style MapLibre fait ici : photographies aériennes de
//   l'IGN sur la France (BD ORTHO, Géoplateforme, Licence ouverte Etalab 2.0), Sentinel-2 cloudless d'EOX ailleurs
//   (usage non commercial, crédit affiché), et par-dessus les noms des villes et villages pris dans le style
//   OpenFreeMap (texte blanc cerné de noir).
// - Carte des faisceaux (dessinée sur un canvas, sans MapLibre) : une mosaïque Sentinel-2 téléchargée une fois,
//   remise dans la projection de la carte embarquée (longitude et latitude linéaires), puis dessinée sous les frontières.
//   Une tuile qui ne vient pas (réseau, CORS) : la carte dessinée, comme avant.
import { projeter } from './ouverture.js'

export const CREDIT_IGN = '© IGN – BD ORTHO®'
export const CREDIT_EOX = 'Sentinel-2 cloudless – s2maps.eu, EOX IT Services GmbH (données Copernicus Sentinel 2024 modifiées)'
// la France métropolitaine et la Corse : en dehors, l'IGN ne sert pas de photo (Sentinel-2 dessous)
export const BORNES_FRANCE = [-5.3, 41.2, 9.7, 51.2]

/** Le style MapLibre « satellite ». `base` : le style OpenFreeMap (adresse ou objet) d'où viennent les noms des villes ;
 * injoignable : les photos seules. `tuiles` : { france, monde } (modèles {z}/{x}/{y}). */
export async function styleSatellite(base, tuiles) {
  let fond = null
  try { fond = typeof base === 'string' ? await (await fetch(base)).json() : base } catch { fond = null }
  const noms = (fond?.layers || [])
    .filter((l) => l.type === 'symbol' && l['source-layer'] === 'place' && !/country|state|continent|province/i.test(l.id))
    .map((l) => ({ ...l, paint: { ...(l.paint || {}), 'text-color': '#ffffff', 'text-halo-color': 'rgba(0, 0, 0, 0.8)',
                                  'text-halo-width': 1.6, 'text-halo-blur': 0.4 } }))
  const sources = {
    monde: { type: 'raster', tiles: [tuiles.monde], tileSize: 256, maxzoom: 14, attribution: CREDIT_EOX },
    france: { type: 'raster', tiles: [tuiles.france], tileSize: 256, maxzoom: 19, bounds: BORNES_FRANCE, attribution: CREDIT_IGN },
  }
  for (const l of noms) if (fond?.sources?.[l.source]) sources[l.source] = fond.sources[l.source]
  return {
    version: 8,
    ...(noms.length && fond?.glyphs ? { glyphs: fond.glyphs } : {}),
    ...(noms.length && fond?.sprite ? { sprite: fond.sprite } : {}),
    sources,
    layers: [
      { id: 'fond', type: 'background', paint: { 'background-color': '#0b0a09' } },
      { id: 'monde', type: 'raster', source: 'monde', paint: { 'raster-fade-duration': 0 } },
      { id: 'france', type: 'raster', source: 'france', minzoom: 5, paint: { 'raster-fade-duration': 0 } },
      ...(noms.length && fond?.glyphs ? noms : []),
    ],
  }
}

/** Le style de la carte en ligne selon le réglage : l'adresse du style OpenFreeMap (« dessin ») ou le style satellite.
 * null : satellite demandé mais rien ne répond (ni le style des noms, ni une tuile d'essai) : pas d'Internet, la carte
 * embarquée prend le relais (comme quand le style OpenFreeMap ne se charge pas). */
export async function styleCarte(donnees) {
  if (donnees?.fond_carte === 'satellite' && donnees.satellite?.france && donnees.satellite?.monde) {
    let base = null
    try { base = await (await fetch(donnees.tuiles)).json() } catch { base = null }
    if (!base) {
      try { await image(donnees.satellite.monde.replace('{z}', 0).replace('{x}', 0).replace('{y}', 0), 4000) } catch { return null }
    }
    return styleSatellite(base || {}, donnees.satellite)
  }
  return donnees.tuiles
}

// ---------------------------------------------------------------- mosaïque pour la carte des faisceaux

const mercY = (lat) => {
  const l = Math.max(-85.05, Math.min(85.05, lat)) * Math.PI / 180
  return (1 - Math.log(Math.tan(l) + 1 / Math.cos(l)) / Math.PI) / 2      // 0 (nord) → 1 (sud)
}

/** Les bornes [ouest, sud, est, nord] (degrés) que montre le cadre c sur un écran L × H, avec une marge. */
export function bornesDuCadre(c, L, H, marge = 0.12) {
  const k = Math.cos(c.lat0 * Math.PI / 180)
  const demi = (c.W / 2 / k) * (1 + marge), haut = (c.W * (H / L) / 2) * (1 + marge)
  return [Math.max(-180, c.u0 / k - demi), Math.max(-85, c.v0 - haut), Math.min(180, c.u0 / k + demi), Math.min(85, c.v0 + haut)]
}

function image(url, delai) {
  return new Promise((ok, ko) => {
    const img = new Image()
    img.crossOrigin = 'anonymous'                // sinon le canvas du film serait « sali » et ne s'encoderait plus
    const id = setTimeout(() => ko(new Error('délai')), delai)
    img.onload = () => { clearTimeout(id); ok(img) }
    img.onerror = () => { clearTimeout(id); ko(new Error('tuile')) }
    img.src = url
  })
}

/** Une mosaïque Sentinel-2 des bornes données, en longitude et latitude linéaires, d'environ `largeur` pixels de large.
 * null si une tuile manque (la carte dessinée prend le relais). */
export async function mosaique(bornes, largeur, modele, { delai = 8000, maxTuiles = 160 } = {}) {
  const [w, s, e, n] = bornes
  if (!(e > w && n > s) || !modele) return null
  let z = Math.max(1, Math.min(10, Math.ceil(Math.log2((largeur * 360) / ((e - w) * 256)))))
  let x0, x1, y0, y1
  for (;; z--) {
    const n2 = 2 ** z
    x0 = Math.floor(((w + 180) / 360) * n2); x1 = Math.min(n2 - 1, Math.floor(((e + 180) / 360) * n2 - 1e-9))
    y0 = Math.floor(mercY(n) * n2); y1 = Math.min(n2 - 1, Math.floor(mercY(s) * n2 - 1e-9))
    if ((x1 - x0 + 1) * (y1 - y0 + 1) <= maxTuiles || z <= 1) break
  }
  const n2 = 2 ** z, cols = x1 - x0 + 1, lignes = y1 - y0 + 1
  const tuiles = []
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
    tuiles.push(image(modele.replace('{z}', z).replace('{x}', x).replace('{y}', y), delai).then((img) => ({ img, x, y })))
  }
  let lues
  try { lues = await Promise.all(tuiles) } catch { return null }
  const merc = document.createElement('canvas')
  merc.width = cols * 256; merc.height = lignes * 256
  const gm = merc.getContext('2d')
  for (const t of lues) gm.drawImage(t.img, (t.x - x0) * 256, (t.y - y0) * 256, 256, 256)
  // remise en latitude linéaire, rangée par rangée
  const sx = (((w + 180) / 360) * n2 - x0) * 256, sw = ((e - w) / 360) * n2 * 256
  const Wp = Math.min(4096, Math.round(sw)), Hp = Math.min(4096, Math.max(2, Math.round(Wp * (n - s) / (e - w) * 1.25)))
  const plat = document.createElement('canvas')
  plat.width = Wp; plat.height = Hp
  const gp = plat.getContext('2d')
  for (let j = 0; j < Hp; j++) {
    const lat = n - ((j + 0.5) / Hp) * (n - s)
    const sy = mercY(lat) * n2 * 256 - y0 * 256
    gp.drawImage(merc, sx, Math.max(0, Math.min(merc.height - 1, sy)), sw, 1, 0, j, Wp, 1)
  }
  return { bornes, image: plat }
}

/** Dessine la mosaïque m dans le cadre c (écran L × H). */
export function dessinerMosaique(g, m, c, L, H, alpha = 1) {
  if (!m || alpha <= 0) return
  const [w, s, e, n] = m.bornes
  const a = projeter(c, w, n, L, H), b = projeter(c, e, s, L, H)
  g.save()
  g.globalAlpha = alpha
  g.imageSmoothingQuality = 'high'
  g.drawImage(m.image, a[0], a[1], b[0] - a[0], b[1] - a[1])
  g.restore()
}

/** Les deux mosaïques de la carte des faisceaux (le cadre des pays, puis celui de la France, plus fin), ou null. */
export async function fondsFaisceaux(donnees, cadrePays, cadreFrance, L = 1920, H = 1080) {
  if (donnees?.fond_carte !== 'satellite' || !donnees.satellite?.monde) return null
  const [pays, france] = await Promise.all([
    mosaique(bornesDuCadre(cadrePays, L, H), L * 1.2, donnees.satellite.monde),
    mosaique(bornesDuCadre(cadreFrance, L, H), L * 1.2, donnees.satellite.monde),
  ])
  return pays ? { pays, france } : null
}

/** Le crédit des images, en bas à droite du canvas (carte des faisceaux et film). */
export function creditSatellite(g, L, H) {
  g.save()
  g.font = `${Math.max(9, Math.round(12 * L / 1920))}px Inter, system-ui, sans-serif`
  g.textAlign = 'right'; g.textBaseline = 'bottom'
  g.fillStyle = 'rgba(242, 236, 226, 0.6)'
  g.shadowColor = 'rgba(0, 0, 0, 0.85)'; g.shadowBlur = 3
  g.fillText(`${CREDIT_EOX} · ${CREDIT_IGN} · noms © OpenStreetMap`, L - 10, H - 8)
  g.restore()
}

// 1.27 : l'ouverture « Terre la nuit » : la carte en ligne passe en nuit, selon Réglages › Fond de carte. Le même filtre
// sert en direct (CSS sur le conteneur de la carte) et dans le film (filtre du canvas), plus un voile bleu nuit.
//   - satellite : la photo assombrie et désaturée ;
//   - dessin : la carte inversée (fond sombre, routes claires), teintes gardées.
export function nuitDe(fond) {
  return fond === 'dessin'
    ? { filtre: 'invert(1) hue-rotate(180deg) brightness(0.8) saturate(0.7)', voile: 'rgba(8, 14, 40, 0.25)' }
    : { filtre: 'brightness(0.55) saturate(0.6) contrast(1.1)', voile: 'rgba(8, 14, 40, 0.35)' }
}
