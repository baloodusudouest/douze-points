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
  if (r <= 30 && g <= 30 && b <= 30) return 'rgb(105, 105, 105)'   // 1.24.2 : le noir d'un drapeau reste visible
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

/** Point d'arrivée de la convergence : chez le propriétaire, sinon le centre de notre pays (table monde), sinon Paris. */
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

/** Le cadre de la carte des pays (tous les points de départ et notre pays). */
export function cadrePays(donnees, monde) {
  const cible = monde?.pays?.[donnees?.notre_pays]?.c ?? arrivee(donnees, monde)
  return cadre([...faisceaux(donnees, monde).map((f) => f.de), cible], { marge: 0.12, largeurMin: 18 })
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

// ---------------------------------------------------------------- 1.22 : le film de l'ouverture, image par image
// Le tournage (lib/Tournage.svelte) calcule lui-même la caméra de chaque image (au lieu de laisser MapLibre voler en
// temps réel) : même trajectoire que `flyTo` de MapLibre (interpolation de van Wijk et Nuij, « courbe » 1,42), mais
// image par image, pour attendre les tuiles de chacune.

const TUILE = 512

/** Coordonnées du monde (pixels) d'un point [lon, lat] au zoom z (Web Mercator, tuiles de 512 px comme MapLibre). */
export function mercator([lon, lat], z) {
  const monde = TUILE * 2 ** z
  const s = Math.min(Math.max(Math.sin((lat * Math.PI) / 180), -0.9999), 0.9999)
  return [((lon + 180) / 360) * monde, (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * monde]
}

/** L'inverse de mercator. */
export function inverse([x, y], z) {
  const monde = TUILE * 2 ** z
  const lon = (x / monde) * 360 - 180
  const n = Math.PI - (2 * Math.PI * y) / monde
  return [lon, (180 / Math.PI) * Math.atan(0.5 * (Math.exp(n) - Math.exp(-n)))]
}

/** La caméra entre a et b ({center, zoom, pitch, bearing}) à l'avancement k (0 → 1, déjà adouci) : le vol de MapLibre. */
export function vol(a, b, k, { largeur = 1920, hauteur = 1080, courbe = 1.42 } = {}) {
  if (k <= 0) return { ...a }
  if (k >= 1) return { ...b }
  const z0 = a.zoom, echelle = 2 ** (b.zoom - z0)
  const de = mercator(a.center, z0), vers = mercator(b.center, z0)
  const delta = [vers[0] - de[0], vers[1] - de[1]]
  const w0 = Math.max(largeur, hauteur), w1 = w0 / echelle, u1 = Math.hypot(delta[0], delta[1])
  const rho = courbe, rho2 = rho * rho
  const sinh = (n) => (Math.exp(n) - Math.exp(-n)) / 2, cosh = (n) => (Math.exp(n) + Math.exp(-n)) / 2
  const tanh = (n) => sinh(n) / cosh(n)
  const r = (i) => {
    const q = (w1 * w1 - w0 * w0 + (i ? -1 : 1) * rho2 * rho2 * u1 * u1) / (2 * (i ? w1 : w0) * rho2 * u1)
    return Math.log(Math.sqrt(q * q + 1) - q)
  }
  let w, u, S
  if (u1 < 1e-6) {
    const sens = w1 < w0 ? -1 : 1
    S = Math.abs(Math.log(w1 / w0)) / rho
    u = () => 0
    w = (s) => Math.exp(sens * rho * s)
  } else {
    const r0 = r(0)
    w = (s) => cosh(r0) / cosh(r0 + rho * s)
    u = (s) => (w0 * ((cosh(r0) * tanh(r0 + rho * s) - sinh(r0)) / rho2)) / u1
    S = (r(1) - r0) / rho
    if (!Number.isFinite(S)) { S = 0; u = () => k; w = () => 1 }
  }
  const s = k * S
  const zoom = S ? z0 + Math.log2(1 / w(s)) : a.zoom + (b.zoom - a.zoom) * k
  const centre = inverse([de[0] + delta[0] * u(s), de[1] + delta[1] * u(s)], z0)
  let dB = (b.bearing ?? 0) - (a.bearing ?? 0)
  if (dB > 180) dB -= 360
  if (dB < -180) dB += 360
  return { center: centre, zoom, pitch: (a.pitch ?? 0) + ((b.pitch ?? 0) - (a.pitch ?? 0)) * k, bearing: (a.bearing ?? 0) + dB * k }
}

export const VOL_PHOTOS = 3000
export const DEPART_CARTE = 5.2         // zoom de départ des zooms quand le cadre de la France n'est pas connu

// ---------------------------------------------------------------- 1.24 : la vue de la France
// Demande du propriétaire du 18/12/2026 : on passait des faisceaux (carte embarquée) au premier zoom d'un coup. Désormais la
// carte embarquée finit sur le cadre de la France (`cadreFrance`), la carte en ligne est posée sur exactement le même
// cadre (`cameraFrance`), un fondu enchaîné de FONDU_FRANCE fait passer de l'une à l'autre, puis la vue de la France
// reste VUE_FRANCE : chaque adresse s'y allume en point lumineux, l'une après l'autre ; puis le premier zoom part.
export const FONDU_FRANCE = 1000
export const VUE_FRANCE = 3000
export const FONDU_ENTREE = FONDU_FRANCE   // nom de la 1.22, gardé

// ---------------------------------------------------------------- 1.25 : le tour à 360° autour de la maison
// Demande du propriétaire du 18/12/2026 : quand tous les invités sont réunis à la maison, la caméra s'incline (APPROCHE_TOUR)
// et fait un tour complet (TOUR) autour d'elle ; les drapeaux de tous les pays de la soirée forment une couronne
// autour de la maison ; puis la plongée et le 12, comme avant.
export const APPROCHE_TOUR = 1500
export const TOUR = 8000
export const ZOOM_TOUR = 16.2
export const PITCH_TOUR = 60

export function cameraTour(maison, bearing = 0) {
  return { center: [maison[0], maison[1]], zoom: ZOOM_TOUR, pitch: PITCH_TOUR, bearing }
}

/** Les pieds des drapeaux : un cercle autour de la maison, d'un rayon de 21 % de la largeur de l'écran au zoom du tour
 * (Web Mercator, tuiles de 512 px). */
export function couronne(maison, n, L) {
  const lat = (maison[1] * Math.PI) / 180
  const mpp = (78271.517 * Math.cos(lat)) / 2 ** ZOOM_TOUR
  const R = 0.21 * L * mpp
  return Array.from({ length: n }, (_, i) => {
    const a = (i / n) * Math.PI * 2
    return [maison[0] + (R * Math.sin(a)) / (111320 * Math.cos(lat)), maison[1] + (R * Math.cos(a)) / 111320]
  })
}

/** La taille d'un drapeau selon sa hauteur à l'écran (vue inclinée) : plus petit au fond, plus grand devant. */
export function echelleDrapeau(y, H) {
  const u = Math.min(1, Math.max(0, (y - H * 0.2) / (H * 0.65)))
  return 0.62 + 0.6 * u
}

/** L'apparition des drapeaux : en 600 ms à `debut`, disparition en 500 ms à `fin`. */
export function eclatDrapeaux(t, debut, fin) {
  if (t < debut) return 0
  const monte = Math.min(1, (t - debut) / 600)
  return t < fin ? monte : monte * Math.max(0, 1 - (t - fin) / 500)
}

// ---------------------------------------------------------------- 1.26 : une minute pile
// Demande du propriétaire du 18/12/2026 : des faisceaux au logo 12 posé, l'ouverture dure une minute pile. Faisceaux, vue de
// la France, convergence, tour et 12 gardent leur durée ; les zooms sur les maisons se partagent le reste (entre
// ZOOM_MIN et ZOOM_MAX chacun) ; ce qui reste encore va au tour (qui raccourcit jusqu'à TOUR_MIN s'il y a beaucoup de
// lieux). Le film tombe pile ; en direct, les tuiles qui tardent peuvent ajouter quelques secondes.
export const MINUTE = 60000
export const ENTREE_DOUZE = 1100            // l'entrée du 12 (zoom fondu de .entree-douze) : le logo est posé
export const ZOOM_MIN = 2000
export const ZOOM_MAX = 9000
export const TOUR_MIN = 4000
export const PLONGEE_FRANCE = 1700          // fin des faisceaux : plongée de la carte embarquée vers la France

/** Le nombre de tours complets d'un tour de `ms` : un tour par TOUR environ (la vitesse reste la même). */
export function toursDe(ms) {
  return Math.max(1, Math.round(ms / TOUR))
}

/** La durée de la scène des faisceaux (carte embarquée), plongée vers la France comprise. */
export function dureeFaisceaux(donnees, monde) {
  return calendrierFaisceaux(faisceaux(donnees, monde).length).fin + PLONGEE_FRANCE
}

/** Après le dernier zoom, jusqu'à la fin du fondu de la plongée (même calendrier que planFilm). */
export function apresZooms(tour) {
  return tour ? 1500 + VOL_PHOTOS + 600 + APPROCHE_TOUR + tour + 200 + 1900 : 1500 + VOL_PHOTOS + 900 + 1900
}

/** Le minutage d'une minute pile : durée de chaque zoom et du tour (ms). `tour` faux : sans tour (carte embarquée). */
export function minutage({ nLieux, faisceauxMs, tour = true }) {
  const tour0 = tour ? TOUR : 0
  const fixe = faisceauxMs + FONDU_FRANCE + (nLieux ? VUE_FRANCE : 0) + apresZooms(tour0) + ENTREE_DOUZE
  let reste = MINUTE - fixe, zoom = 0
  if (nLieux) {
    zoom = Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, Math.floor(reste / nLieux)))
    reste -= zoom * nLieux
  }
  const t = tour ? Math.max(TOUR_MIN, tour0 + reste) : 0
  return { zoom, tour: t,
    total: faisceauxMs + FONDU_FRANCE + (nLieux ? VUE_FRANCE : 0) + zoom * nLieux + apresZooms(t) + ENTREE_DOUZE }
}

/** La caméra MapLibre qui montre exactement le cadre c de la carte embarquée sur un écran large de L pixels : même
 * centre, même échelle (Web Mercator, tuiles de 512 px ; au centre, Mercator et la projection embarquée coïncident). */
export function cameraFrance(c, L) {
  const k = Math.cos((c.lat0 * Math.PI) / 180)
  return { center: [c.u0 / k, c.v0], zoom: Math.log2((L * k * 360) / (c.W * TUILE)), pitch: 0, bearing: 0 }
}

/** Les instants (ms) où chaque adresse s'allume sur la vue de la France : de `debut` + 250 ms, sur 60 % de la vue au
 * plus, 450 ms d'écart au plus. */
export function allumagePoints(n, { debut = 0, duree = VUE_FRANCE } = {}) {
  const ecart = n > 1 ? Math.min(450, (duree * 0.6) / (n - 1)) : 0
  return Array.from({ length: n }, (_, i) => Math.round(debut + 250 + i * ecart))
}

/** L'éclat (0 → 1) d'un point d'adresse au temps t : il s'allume en 400 ms à `allume`, s'éteint en 600 ms à `eteint`. */
export function eclatPoint(t, allume, eteint) {
  if (t < allume) return 0
  const monte = Math.min(1, (t - allume) / 400)
  return t < eteint ? monte : monte * Math.max(0, 1 - (t - eteint) / 600)
}

/** Le plan du film après les faisceaux (temps en ms depuis le début du film) : mouvements de caméra, apparition de
 * chaque lieu, convergence, vol des photos, plongée, fondu ; et les repères des étapes (s) pour la télécommande. */
export function planFilm(groupes, maison, dureeFaisceaux, camConvergence, camFrance = null, nPays = 0, minute = null) {
  const d = minute?.zoom || dureeZoom(groupes.length)
  const dureeTour = minute?.tour || TOUR
  const depart = camFrance ? { ...camFrance } : { center: maison, zoom: DEPART_CARTE, pitch: 0, bearing: 0 }
  const mouvements = [], apparitions = []
  // 1.24 : fondu vers la carte en ligne, puis la vue de la France (s'il y a des lieux)
  const france = { debut: dureeFaisceaux, fin: dureeFaisceaux + FONDU_FRANCE + (groupes.length ? VUE_FRANCE : 0),
    points: allumagePoints(groupes.length, { debut: dureeFaisceaux + FONDU_FRANCE }) }
  let t = france.fin, cam = depart
  groupes.forEach((gr, i) => {
    const z = zoomDuLieu(gr.lieu)
    const vers = { center: [gr.lieu.lon, gr.lieu.lat], zoom: z.zoom, pitch: z.pitch, bearing: capDuLieu(i) }
    const dv = Math.round(d * 0.55)
    mouvements.push({ debut: t, fin: t + dv, de: cam, vers })
    t += dv
    apparitions.push(t)
    t += d - dv
    cam = vers
  })
  const convergence = t
  const cc = { pitch: 0, bearing: 0, ...camConvergence }
  mouvements.push({ debut: t, fin: t + 1400, de: cam, vers: cc })
  const volPhotos = { debut: t + 1500, fin: t + 1500 + VOL_PHOTOS }
  const arrivee = volPhotos.fin
  // 1.25 : le tour à 360° (s'il y a des pays), puis la plongée
  let plongee = arrivee + 900, tour = null, avantPlongee = cc
  if (nPays) {
    const approche = { debut: arrivee + 600, fin: arrivee + 600 + APPROCHE_TOUR }
    const ct = cameraTour(maison, 0)
    mouvements.push({ debut: approche.debut, fin: approche.fin, de: cc, vers: ct })
    tour = { debut: approche.fin, fin: approche.fin + dureeTour, approche }
    mouvements.push({ debut: tour.debut, fin: tour.fin, de: ct, vers: ct, tour: true, tours: toursDe(dureeTour) })
    plongee = tour.fin + 200
    avantPlongee = ct
  }
  mouvements.push({ debut: plongee, fin: plongee + 1700, de: avantPlongee, vers: { center: maison, ...PLONGEE } })
  const fondu = { debut: plongee + 1250, fin: plongee + 1900 }
  const duree = fondu.fin
  return { depart, mouvements, apparitions, convergence, volPhotos, arrivee, plongee, fondu, duree, debutCarte: dureeFaisceaux, france,
    tour, reperes: { zooms: dureeFaisceaux / 1000, convergence: convergence / 1000, plongee: plongee / 1000,
                     ...(tour ? { tour: tour.approche.debut / 1000 } : {}) } }
}

/** La caméra du plan au temps t (ms). */
export function cameraA(plan, t, taille) {
  let cam = plan.depart
  for (const m of plan.mouvements) {
    if (t < m.debut) break
    if (t < m.fin && m.tour) return { ...m.de, bearing: (m.de.bearing ?? 0) + 360 * (m.tours || 1) * doux((t - m.debut) / (m.fin - m.debut)) }
    if (t < m.fin) return vol(m.de, m.vers, doux((t - m.debut) / (m.fin - m.debut)), taille)
    cam = m.vers
  }
  return { ...cam }
}

/** Le repère suivant (s) après la position p (s) dans le film ; null : plus de repère (la fin). */
export function repereSuivant(reperes, p) {
  const r = ['zooms', 'convergence', 'tour', 'plongee'].map((k) => reperes?.[k]).filter((x) => Number.isFinite(x) && x > p + 0.05)
  return r.length ? Math.min(...r) : null
}

/** L'étape à annoncer à la position p (s) du film. */
export function etapeDuFilm(reperes, p) {
  if (Number.isFinite(reperes?.convergence) && p >= reperes.convergence) return 'convergence'
  if (Number.isFinite(reperes?.zooms) && p >= reperes.zooms) return 'zooms'
  return 'carte'
}

// ---------------------------------------------------------------- 1.27 : l'ouverture « Terre la nuit »
// Choix du propriétaire du 18/12/2026 (maquette « La Terre la nuit — la minute ») : sur la Terre la nuit, les pays de la soirée
// s'allument aux couleurs de leur drapeau, du plus lointain au plus proche de notre pays (la caméra suit chacun :
// l'Australie n'est pas dans la vue de l'Europe), notre pays en dernier ; zoom sur la France ; (zooms un par un sur
// chaque maison, si Réglages le demande) ; toutes les maisons des invités à l'écran ; les faisceaux filent vers la
// maison ; drapeaux et visages tournent autour d'elle ; tout se mêle et forme le 12 doré. Une minute pile, le 12 compris.
// Les pays prennent le temps qui reste (NUIT.parPaysMin au moins chacun).
export const NUIT = { intro: 2500, france: 2500, zoomFrance: 3000, zoomMaison: 3500, maisons: 4000, faisceaux: 4500,
                      tour: 6500, melange: 3500, parPaysMin: 450, approche: 1200, volPhotos: 3000, traits: 1500 }

/** Le déroulé d'une minute : { intro, pays, france, zoomFrance, zooms, maisons, faisceaux, tour, melange } ({debut, fin}
 * en ms), `duree` et `parPays`. `enLigne` faux (pas de carte en ligne) : ni zooms un par un ni tour (le globe va au bout). */
export function deroule({ nPays, nLieux, zooms = false, enLigne = true, tour = true }) {
  const t = enLigne && tour ? NUIT.tour : 0
  const base = NUIT.intro + NUIT.france + NUIT.zoomFrance + NUIT.maisons + NUIT.faisceaux + t + NUIT.melange
  // un zoom par lieu : 3,5 s, moins si les pays n'ont plus leur temps minimum (1,5 s au moins)
  const parZoom = enLigne && zooms && nLieux
    ? Math.max(1500, Math.min(NUIT.zoomMaison, (MINUTE - base - nPays * NUIT.parPaysMin) / nLieux)) : 0
  const z = parZoom * nLieux
  const fixe = base + z
  const pays = Math.max(nPays * NUIT.parPaysMin, MINUTE - fixe)
  const p = {}
  let c = 0
  for (const [k, d] of [['intro', NUIT.intro], ['pays', pays], ['france', NUIT.france], ['zoomFrance', NUIT.zoomFrance],
                        ['zooms', z], ['maisons', NUIT.maisons], ['faisceaux', NUIT.faisceaux], ['tour', t], ['melange', NUIT.melange]]) {
    p[k] = { debut: c, fin: c + d }
    c += d
  }
  p.duree = c
  p.parPays = nPays ? pays / nPays : 0
  p.parZoom = parZoom
  return p
}

/** Les pays de la soirée, du plus lointain au plus proche de notre pays (sans lui), avec leur centre. */
export function paysDuPlusLoin(donnees, monde) {
  const notre = donnees?.notre_pays
  const ref = monde?.pays?.[notre]?.c ?? arrivee(donnees, monde)
  const r = Math.PI / 180
  const dist = ([lon, lat]) => Math.acos(Math.min(1, Math.sin(lat * r) * Math.sin(ref[1] * r) +
    Math.cos(lat * r) * Math.cos(ref[1] * r) * Math.cos((lon - ref[0]) * r)))
  return (donnees?.pays ?? [])
    .filter((p) => p.code !== notre && monde?.pays?.[p.code]?.c)
    .map((p) => ({ ...p, c: monde.pays[p.code].c, d: dist(monde.pays[p.code].c) }))
    .sort((a, b) => b.d - a.d)
}

/** Le rayon (px) du globe orthographique qui, en son centre, a la même échelle que la caméra MapLibre `cam`
 * (Web Mercator, tuiles de 512 px) : le globe finit exactement sur la vue de la carte en ligne. */
export function rayonDeCamera(cam) {
  const lat = ((cam.center?.[1] ?? 0) * Math.PI) / 180
  return (TUILE * 2 ** cam.zoom) / (2 * Math.PI * Math.cos(lat))
}

/** La projection orthographique : [x, y, c] (c < 0 : face cachée du globe). */
export function ortho(lon, lat, l0, p0, R, cx, cy) {
  const r = Math.PI / 180, f = lat * r, l = (lon - l0) * r, f0 = p0 * r
  const c = Math.sin(f0) * Math.sin(f) + Math.cos(f0) * Math.cos(f) * Math.cos(l)
  return [cx + R * Math.cos(f) * Math.sin(l), cy - R * (Math.cos(f0) * Math.sin(f) - Math.sin(f0) * Math.cos(f) * Math.cos(l)), c]
}

/** La caméra du globe au temps t (ms) : { l0, p0, R }. `ordre` : centres des pays, du plus lointain au plus proche ;
 * `notre` : centre de notre pays ; `camFrance` : caméra MapLibre de la vue de la France ; `camMaisons` (globe jusqu'au
 * bout) : { center, R } du cadre de toutes les maisons. */
export function cameraGlobe(d, t, { ordre, notre, camFrance, camMaisons = null, H }) {
  const R0 = H * 0.44
  const n = ordre.length
  const centre = (i) => (n ? ordre[Math.max(0, Math.min(n - 1, i))] : notre)
  const entre = (a, b, u) => {
    let dl = b[0] - a[0]
    if (dl > 180) dl -= 360
    if (dl < -180) dl += 360
    return [a[0] + dl * u, a[1] + (b[1] - a[1]) * u]
  }
  if (t < d.pays.debut) { const c = centre(0); return { l0: c[0], p0: c[1], R: R0 } }
  if (t < d.pays.fin && n) {
    const f = Math.min(n - 1, (t - d.pays.debut) / d.parPays), i = Math.floor(f)
    // la caméra reste sur le pays allumé, puis file vers le suivant pendant la fin du créneau (arrivée à son allumage)
    const u = doux((f - i - 0.55) / 0.45)
    const c = entre(centre(i), centre(i + 1), u)
    return { l0: c[0], p0: c[1], R: H * (0.44 + 0.06 * Math.sin(Math.PI * u) * 0.5) }
  }
  if (t < d.zoomFrance.debut) {
    const u = doux(Math.min(1, (t - d.france.debut) / (0.8 * (d.france.fin - d.france.debut))))
    const c = entre(centre(n - 1), notre, u)
    return { l0: c[0], p0: c[1], R: R0 }
  }
  const RF = rayonDeCamera(camFrance)
  if (t < d.zoomFrance.fin || !camMaisons) {
    const u = doux(Math.min(1, (t - d.zoomFrance.debut) / (d.zoomFrance.fin - d.zoomFrance.debut)))
    const c = entre(notre, camFrance.center, u)
    return { l0: c[0], p0: c[1], R: Math.exp(Math.log(R0) + (Math.log(RF) - Math.log(R0)) * u) }
  }
  const u = doux(Math.min(1, (t - d.zoomFrance.fin) / 1500))
  const c = entre(camFrance.center, camMaisons.center, u)
  return { l0: c[0], p0: c[1], R: Math.exp(Math.log(RF) + (Math.log(camMaisons.R) - Math.log(RF)) * u) }
}

/** Le cadre (centre et rayon du globe) qui montre toutes les maisons et chez nous, à 36 % de la hauteur. */
export function globeDesMaisons(points, H) {
  const r = Math.PI / 180
  const c = [points.reduce((s, p) => s + p[0], 0) / points.length, points.reduce((s, p) => s + p[1], 0) / points.length]
  const ecart = Math.max(0.02, ...points.map(([lo, la]) => Math.hypot((lo - c[0]) * Math.cos(c[1] * r), la - c[1]))) * r
  return { center: c, R: Math.min((H * 0.36) / ecart, 4e6) }
}

/** Le cercle intérieur des visages pendant le tour : n points autour de la maison, à 9 % de la largeur de l'écran. */
export function cercleVisages(maison, n, L) {
  const lat = (maison[1] * Math.PI) / 180
  const mpp = (78271.517 * Math.cos(lat)) / 2 ** ZOOM_TOUR
  const R = 0.09 * L * mpp
  return Array.from({ length: n }, (_, i) => {
    const a = (i / Math.max(1, n)) * Math.PI * 2 + Math.PI / 4
    return [maison[0] + (R * Math.sin(a)) / (111320 * Math.cos(lat)), maison[1] + (R * Math.cos(a)) / 111320]
  })
}

/** Le plan du film pour la partie « carte en ligne » (à partir de la fin du zoom sur la France). */
export function planNuit(d, groupes, maison, camFrance, camMaisons, { zooms = false } = {}) {
  const mouvements = [], apparitions = []
  let cam = { pitch: 0, bearing: 0, ...camFrance }
  if (zooms && d.zooms.fin > d.zooms.debut) {
    groupes.forEach((gr, i) => {
      const t0 = d.zooms.debut + i * d.parZoom
      const z = zoomDuLieu(gr.lieu)
      const vers = { center: [gr.lieu.lon, gr.lieu.lat], zoom: z.zoom, pitch: z.pitch, bearing: capDuLieu(i) }
      mouvements.push({ debut: t0, fin: t0 + Math.round(d.parZoom * 0.55), de: cam, vers })
      apparitions.push(t0 + Math.round(d.parZoom * 0.55))
      cam = vers
    })
  }
  const cm = { pitch: 0, bearing: 0, ...camMaisons }
  mouvements.push({ debut: d.maisons.debut, fin: d.maisons.debut + 1500, de: cam, vers: cm })
  if (!apparitions.length) groupes.forEach((_, i) => apparitions.push(d.maisons.debut + 1500 + Math.round((i * 2000) / Math.max(1, groupes.length))))
  const traits = { debut: d.faisceaux.debut, fin: d.faisceaux.debut + NUIT.traits }
  const volPhotos = { debut: traits.fin, fin: traits.fin + NUIT.volPhotos }
  let tour = null, avant = cm
  if (d.tour.fin > d.tour.debut) {
    const ct = cameraTour(maison, 0)
    mouvements.push({ debut: d.tour.debut, fin: d.tour.debut + NUIT.approche, de: cm, vers: ct })
    const rot = { debut: d.tour.debut + NUIT.approche, fin: d.tour.fin + d.melange.fin - d.melange.debut }
    mouvements.push({ debut: rot.debut, fin: rot.fin, de: ct, vers: ct, tour: true, tours: toursDe(rot.fin - rot.debut) })
    tour = { debut: d.tour.debut, fin: d.tour.fin, approche: { debut: d.tour.debut, fin: rot.debut } }
    avant = ct
  }
  const melange = { debut: d.melange.debut, particules: d.melange.debut + 2400, logo: { debut: d.melange.debut + 2000, fin: d.melange.debut + 2800 } }
  return { depart: { pitch: 0, bearing: 0, ...camFrance }, mouvements, apparitions, traits, volPhotos, arrivee: volPhotos.fin,
    tour, melange, avant, duree: d.duree, debutCarte: d.zoomFrance.fin,
    reperes: { zooms: d.zoomFrance.debut / 1000, convergence: d.maisons.debut / 1000,
               ...(tour ? { tour: d.tour.debut / 1000 } : {}), plongee: d.melange.debut / 1000 } }
}
