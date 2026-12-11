// 1.21 : les calculs de l'ouverture « tout le monde est là » (carte, faisceaux, zooms), sans écran ni réseau :
// testés par node (frontend/src/lib/ouverture.test.mjs, lancé par tests/test_ouverture_js.py).
//
// Projection : équirectangulaire corrigée par le cosinus de la latitude du centre (les distances restent justes à
// l'échelle de l'Europe ; aucune bibliothèque). Un « cadre » = centre (u0, v0) et largeur W, en degrés corrigés :
// u = longitude × cos(lat0), v = latitude.

/** Ordre des étapes (même liste que OUVERTURE_ETAPES dans app/main.py). */
export const ETAPES = ['generique', 'carte', 'zooms', 'convergence', 'douze', 'fini']

/** L'étape qui suit (« fini » reste « fini »). */
export function suivante(etape) {
  const i = ETAPES.indexOf(etape)
  return i < 0 || i >= ETAPES.length - 1 ? 'fini' : ETAPES[i + 1]
}

/** La première étape à jouer : pas de générique déposé → la carte. */
export function premiere(donnees) {
  return donnees?.generique?.present ? 'generique' : 'carte'
}

/** Le cadre qui contient tous les points [lon, lat] (marge comprise), au rapport largeur / hauteur de l'écran. */
export function cadre(points, { marge = 0.18, ratio = 16 / 9, largeurMin = 4 } = {}) {
  const pts = points.filter((p) => p && Number.isFinite(p[0]) && Number.isFinite(p[1]))
  if (!pts.length) return { lat0: 46.5, u0: 2.5 * Math.cos(46.5 * Math.PI / 180), v0: 46.5, W: 30 }
  const lats = pts.map((p) => p[1])
  const lat0 = (Math.min(...lats) + Math.max(...lats)) / 2
  const k = Math.cos(lat0 * Math.PI / 180)
  const us = pts.map((p) => p[0] * k), vs = lats
  let uMin = Math.min(...us), uMax = Math.max(...us), vMin = Math.min(...vs), vMax = Math.max(...vs)
  let W = Math.max(uMax - uMin, (vMax - vMin) * ratio, largeurMin)
  W *= 1 + 2 * marge
  return { lat0, u0: (uMin + uMax) / 2, v0: (vMin + vMax) / 2, W }
}

/** [x, y] à l'écran (L × H pixels) d'un point [lon, lat] dans le cadre c. */
export function projeter(c, lon, lat, L, H) {
  const k = Math.cos(c.lat0 * Math.PI / 180)
  return [L / 2 + ((lon * k - c.u0) / c.W) * L, H / 2 - ((lat - c.v0) / c.W) * L]
}

/** Le cadre entre a et b au temps t (0 → 1) : la largeur varie en échelle logarithmique (zoom régulier). */
export function interpoler(a, b, t) {
  if (t <= 0) return { ...a }
  if (t >= 1) return { ...b }
  const e = t
  return {
    lat0: a.lat0 + (b.lat0 - a.lat0) * e,
    u0: a.u0 + (b.u0 - a.u0) * e,
    v0: a.v0 + (b.v0 - a.v0) * e,
    W: Math.exp(Math.log(a.W) + (Math.log(b.W) - Math.log(a.W)) * e),
  }
}

/** Douceur d'entrée et de sortie. */
export const doux = (t) => (t <= 0 ? 0 : t >= 1 ? 1 : t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2)

/** Le point d'un arc de a vers b (écran, [x, y]) au temps t : courbe de Bézier quadratique bombée vers le haut. */
export function surArc(a, b, t, bombe = 0.22) {
  const dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1
  let nx = -dy / d, ny = dx / d
  if (ny > 0) { nx = -nx; ny = -ny }                       // toujours bombé vers le haut de l'écran
  const cx = (a[0] + b[0]) / 2 + nx * d * bombe, cy = (a[1] + b[1]) / 2 + ny * d * bombe
  const u = 1 - t
  return [u * u * a[0] + 2 * u * t * cx + t * t * b[0], u * u * a[1] + 2 * u * t * cy + t * t * b[1]]
}

/** Couleur CSS d'un triplet RVB. Le blanc adouci des lumières reste blanc ; le noir (lampe éteinte) devient gris. */
export function rvb([r, g, b]) {
  if (r <= 30 && g <= 30 && b <= 30) return 'rgb(70, 70, 70)'
  return `rgb(${r}, ${g}, ${b})`
}

/** Les décalages (en pixels) des bandes d'un faisceau : une par couleur du drapeau, côte à côte. */
export function bandes(n, largeur) {
  return Array.from({ length: n }, (_, i) => (i - (n - 1) / 2) * largeur)
}

/** Calendrier des faisceaux : départ de chacun (ms), durée du trajet, fin totale (pulsation comprise). */
export function calendrierFaisceaux(n, { entree = 800, trajet = 1700, ecartMax = 260, etalement = 3200, pulsation = 1300 } = {}) {
  const ecart = n > 1 ? Math.min(ecartMax, etalement / (n - 1)) : 0
  const departs = Array.from({ length: n }, (_, i) => entree + i * ecart)
  const arrivee = (departs.at(-1) ?? entree) + trajet
  return { departs, trajet, arrivee, fin: arrivee + pulsation }
}

/** Durée du zoom de chaque lieu : 60 s en tout au plus, entre 2 et 5 s chacun (Ultron, constat 6). */
export function dureeZoom(nbLieux, { budget = 60000, min = 2000, max = 5000 } = {}) {
  if (nbLieux <= 0) return 0
  return Math.max(min, Math.min(max, Math.round(budget / nbLieux)))
}

/** Le zoom MapLibre d'un lieu : jusqu'aux toits pour un point « maison », la commune sinon. */
export function zoomDuLieu(lieu) {
  return lieu?.precision === 'maison' ? { zoom: 17.6, pitch: 58 } : { zoom: 12.2, pitch: 25 }
}

/** Point d'arrivée de la convergence : chez Julien, sinon le centre de notre pays (table monde), sinon Paris. */
export function arrivee(donnees, monde) {
  if (donnees?.chez_moi) return [donnees.chez_moi.lon, donnees.chez_moi.lat]
  const c = monde?.pays?.[donnees?.notre_pays]?.c
  return c ? [c[0], c[1]] : [2.35, 48.86]
}

/** Les faisceaux : un par pays de la soirée qui a un point de départ connu ; notre pays n'en lance pas vers lui-même. */
export function faisceaux(donnees, monde) {
  const cible = monde?.pays?.[donnees?.notre_pays]?.c
  if (!cible) return []
  return (donnees?.pays ?? [])
    .filter((p) => p.code !== donnees.notre_pays && monde.pays[p.code]?.c)
    .map((p) => ({ code: p.code, de: monde.pays[p.code].c, vers: cible, couleurs: p.couleurs?.length ? p.couleurs : [[229, 85, 159]] }))
}

/** Les invités d'un groupe, dans l'ordre de la liste des invités. */
export function invitesDu(groupe, donnees) {
  const parId = new Map((donnees?.invites ?? []).map((g) => [g.id, g]))
  return (groupe?.invites ?? []).map((id) => parId.get(id)).filter(Boolean)
}

/** Initiale affichée quand la photo manque. */
export const initiale = (prenom) => (String(prenom || '?').trim()[0] || '?').toUpperCase()

/** Le cap de la caméra sur le i-ième lieu (un coup à gauche, un coup à droite). */
export const capDuLieu = (i) => (i % 2 ? 1 : -1) * (8 + (i * 7) % 18)

/** La vue finale de la plongée sur la maison (1.21.1). */
export const PLONGEE = { zoom: 18.6, pitch: 62, bearing: 18 }

/** 1.21.1 : les vues à préchauffer avant les zooms (tuiles chargées d'avance, plus d'écran noir) : pour chaque lieu,
 * deux zooms intermédiaires du vol et la vue d'arrivée ; puis chez nous, de loin, à mi-hauteur et au bout de la plongée. */
export function vuesAPrechauffer(groupes, maison) {
  const vues = []
  ;(groupes ?? []).forEach((gr, i) => {
    const centre = [gr.lieu.lon, gr.lieu.lat]
    const z = zoomDuLieu(gr.lieu)
    vues.push({ center: centre, zoom: 8.5, pitch: 0, bearing: 0 })
    vues.push({ center: centre, zoom: Math.max(9, z.zoom - 3), pitch: z.pitch / 2, bearing: capDuLieu(i) })
    vues.push({ center: centre, zoom: z.zoom, pitch: z.pitch, bearing: capDuLieu(i) })
  })
  if (maison) {
    vues.push({ center: maison, zoom: 9, pitch: 0, bearing: 0 })
    vues.push({ center: maison, zoom: 14, pitch: 40, bearing: PLONGEE.bearing })
    vues.push({ center: maison, ...PLONGEE })
  }
  return vues
}
