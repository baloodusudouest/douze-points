// 1.44 (demande du propriétaire du 24/12/2026, propositions filmées et choisies par lui) : la trame de cœurs. Une grille de
// 48 × 27 cœurs qui ne bougent jamais : seules leur taille et leur couleur changent. 1.48 : le décor de tous les écrans de la télé. Calcul pur (`champ…`), puis un peintre sur un canvas.
import { lireJuste } from './drapeauJuste.js'
import { C, decoupeCss, points, DEPART, E, enMonde, rvb, suivre } from './habillage.js'
export const GL = 48, GH = 27, CASES = GL * GH
export const BLANC = [255, 250, 242]
const T = 2 * Math.PI, S = Math.sin
const borne = (x) => Math.min(1, Math.max(0, x))
const doux = (x, a, b) => { const k = borne((x - a) / (b - a)); return k * k * (3 - 2 * k) }
const cloche = (x, l) => Math.exp(-((x / l) ** 2))
const melange = (a, b, k) => a + (b - a) * k

// chaque case : position (0 à 1) et distance au centre (en hauteurs d'écran)
const U = new Float32Array(CASES), V = new Float32Array(CASES), R = new Float32Array(CASES)
for (let i = 0; i < CASES; i++) {
  U[i] = ((i % GL) + 0.5) / GL; V[i] = (Math.floor(i / GL) + 0.5) / GH; R[i] = Math.hypot((U[i] - 0.5) * (16 / 9), V[i] - 0.5)
}
/** Des vagues lentes, de 0 à 1. */
const bruit = (i, t, k = 1, s = 0) => 0.5
  + 0.275 * S(T * (1.1 * k * U[i] + 0.35 * k * V[i] - 0.16 * t) + s + 1.6 * S(T * (0.7 * k * V[i] + 0.09 * t) + s))
  + 0.225 * S(T * (1.7 * k * V[i] - 0.8 * k * U[i] + 0.21 * t) + 2 * s)
/** Une onde partie du centre il y a `k` secondes. */
const onde = (r, k) => (k > 0 && k < 3 ? cloche(r - k * 1.5, 0.16) * Math.exp(-0.7 * k) : 0)

/** Un champ : { taille: 0 à 1,4 par case, couleur: RVB par case, fond: [r, v, b] uni, ou un nombre (la couleur des cases, adoucie) }. */
export const nouveauChamp = () => ({ taille: new Float32Array(CASES), couleur: new Float32Array(CASES * 3), fond: 0.1, trous: [], h: 0, vif: false, sujet: null, prec: null, part: 1 })

// ---- le compte à rebours au rythme d'un cœur (sa version « C », revue avec lui)
// Les chiffres de 0 à 5, dessinés une fois pour toutes en cœurs (Inter gras) : 20 lignes de 20 cases en hexadécimal, à
// partir de la ligne 4 et de la colonne 13. Rien à charger ni à mesurer : même dessin partout.
const CHIFFRES = [
  'fc0 3fe0 7ff8 7cf8 f87c f03c 1f03c 1e03e 1e01e 1e01e 1e01e 1e01e 1e01e 1f03e f03c f03c f878 7ff8 3ff0 1fe0',
  '3e0 7e0 fe0 3fe0 3de0 39e0 21e0 1e0 1e0 1e0 1e0 1e0 1e0 1e0 1e0 1e0 1e0 1e0 1e0 1e0',
  'fc0 3ff0 7ff8 7cf8 f07c f03c 3c 38 78 f8 1f0 3e0 7c0 f80 1f00 3e00 7c00 fffc fffc fffc',
  'fc0 3ff0 7ff8 fcf8 f07c f03c 3c 78 7f0 7e0 7f0 1f8 3c 3c f03c f03c f87c 7ff8 7ff8 1fe0',
  '1f0 1f0 3f0 7f0 7f0 f70 1e70 1e70 3c70 3870 7870 f070 f070 1fffe 1fffe 1fffe 1fffe 70 70 70',
  '7ff8 7ff8 7ff8 7ff8 7000 7000 7000 f7e0 fff0 fff8 f878 3c 3c 3c f03c f03c f878 7ff8 3ff0 1fc0',
].map((d) => {
  const m = new Uint8Array(CASES)
  d.split(' ').forEach((ligne, y) => { const n = parseInt(ligne, 16); for (let x = 0; x < 20; x++) if ((n >> (19 - x)) & 1) m[(y + 4) * GL + x + 13] = 1 })
  return m
})
/** Le chiffre affiché à `t` secondes du compte (5 → 0). */
export const chiffreA = (t) => Math.max(0, 5 - Math.floor(Math.max(0, t)))
/** Les cases blanches d'un chiffre. */
export const masque = (c) => CHIFFRES[c]
// le front de l'onde : assez lent sur le chiffre pour voir le 5 devenir 4 (une demi-seconde), puis il file aux bords
const ETAPES = [[0, 0], [0.08, 0.05], [0.55, 0.47], [0.8, 1.15]]
export function front(k) {
  if (k < 0) return -1
  for (let i = 1; i < ETAPES.length; i++) if (k <= ETAPES[i][0]) {
    const [a, ra] = ETAPES[i - 1], [b, rb] = ETAPES[i]
    return melange(ra, rb, (k - a) / (b - a))
  }
  return 1.15
}
/** Le double battement : un coup fort, un plus doux 0,24 s après. */
const pouls = (k) => Math.min(1, Math.exp(-k / 0.1) + (k >= 0.24 ? 0.7 * Math.exp(-(k - 0.24) / 0.16) : 0))

/** Le compte à rebours, `t` secondes après son départ. À chaque seconde, une onde part du centre ; à son passage, chaque cœur
 * gonfle et prend sa nouvelle couleur : blanc s'il fait partie du nouveau chiffre, rouge sinon. `calme` : ni onde ni battement. */
export function champRebours(ch, t, h, { calme = false } = {}) {
  if (enMonde()) { Object.assign(ch, { sujet: { type: 'rebours', t: Math.max(0, t), calme }, trous: [], h, vif: false, prec: null, part: 1 }); return ch }
  const c = chiffreA(t), k = calme ? 0.99 : Math.min(0.999, Math.max(0, t) - (5 - c)), neuf = CHIFFRES[c], vieux = CHIFFRES[c + 1]
  const r1 = front(k), r2 = front(k - 0.24), b = calme ? 0.4 : pouls(k)
  const bat = calme ? 0 : 0.05 * Math.exp(-k / 0.1) + (k > 0.24 ? 0.03 * Math.exp(-(k - 0.24) / 0.12) : 0)
  for (let i = 0; i < CASES; i++) {
    const passe = calme ? 1 : doux(r1 - R[i], -0.015, 0.015), avant = vieux ? vieux[i] : 0
    const blanc = neuf[i] * passe + avant * (1 - passe)
    const e1 = calme || k > 0.85 ? 0 : cloche(R[i] - r1, 0.055), e2 = calme || k <= 0.24 ? 0 : cloche(R[i] - r2, 0.05)
    ch.taille[i] = Math.min(1.38, (blanc > 0.5 ? 1.02 : 0.5 + 0.16 * bruit(i, h)) * (1 + bat) + e1 * (neuf[i] !== avant ? 0.5 : 0.38) + e2 * 0.26)
    for (let x = 0; x < 3; x++) ch.couleur[i * 3 + x] = melange(melange(C.rebours[x], C.eclat[x], Math.min(1, e1 + e2)), C.chiffre[x], blanc)
  }
  const l = 255 * (0.12 + 0.34 * b)
  ch.fond = C.lueur.map((x) => l * x)
  
  return ch
}

/** Un peintre pour un canvas : peindre(champ). `document` et `Path2D` seulement ici. */
export function peintreCoeurs(toile) {
  const g = toile.getContext('2d'), cx = toile.width / GL, cy = toile.height / GH
  const coeur = new Path2D(E === DEPART ? 'M0,.94C-.35,.6 -.97,.22 -.97,-.32C-.97,-.68 -.7,-.86 -.47,-.86C-.24,-.86 -.08,-.72 0,-.5C.08,-.72 .24,-.86 .47,-.86C.7,-.86 .97,-.68 .97,-.32C.97,.22 .35,.6 0,.94Z'
    : E.motif.trace.replace(/-?[\d.]+/g, (x) => ((+x - 50) / 50).toFixed(3) + ' '))
  const petit = Object.assign(document.createElement('canvas'), { width: GL, height: GH }), gp = petit.getContext('2d'), image = gp.createImageData(GL, GH)
  image.data.fill(255)
  return ({ taille, couleur, fond }) => {
    g.setTransform(1, 0, 0, 1, 0, 0)
    g.fillStyle = Array.isArray(fond) ? `rgb(${fond.map(Math.round).join()})` : '#000'
    g.fillRect(0, 0, toile.width, toile.height)
    if (!Array.isArray(fond)) {
      for (let i = 0; i < CASES; i++) for (let c = 0; c < 3; c++) image.data[i * 4 + c] = couleur[i * 3 + c]
      gp.putImageData(image, 0, 0)
      g.globalAlpha = fond; g.drawImage(petit, 0, 0, toile.width, toile.height); g.globalAlpha = 1
    }
    for (let i = 0; i < CASES; i++) {
      const q = Math.min(1.4, taille[i]) * C.gros * cx / 2
      if (q < 0.4) continue
      g.setTransform(q, 0, 0, q, ((i % GL) + 0.5) * cx, (Math.floor(i / GL) + 0.5) * cy)
      g.fillStyle = `rgb(${couleur[i * 3] | 0},${couleur[i * 3 + 1] | 0},${couleur[i * 3 + 2] | 0})`
      g.fill(coeur)
    }
    g.setTransform(1, 0, 0, 1, 0, 0)
  }
}

// ================================================================ 1.48 (vidéo validée par le propriétaire le 25/12/2026) : un
// seul décor pour tous les écrans de la télé. La couleur a un sens : l'attente (rouge, rose, turquoise), le drapeau quand on
// parle d'un pays, l'or pour gagner. Les cœurs s'écartent autour de ce qu'on lit (`trous`, en parts de l'écran), une onde
// partie du centre fait passer d'un écran à l'autre (`passer`).
const lissage = (a, b, k) => [melange(a[0], b[0], k), melange(a[1], b[1], k), melange(a[2], b[2], k)]
/** Les couleurs : (case, heure) → [r, v, b]. */
export const ATTENTE = (i, h) => {
  const a = doux(houle(i, h * 0.5, 0.8, 2), 0.35, 0.7), b = doux(houle(i, h * 0.6, 0.9, 5), 0.72, 0.9)
  return lissage(lissage(C.attente[0], C.attente[1], a), C.attente[2], b)
}
export const DORE = (i, h) => lissage(C.or[0], C.or[1], bruit(i, h * 0.8, 1, 3))
export const ROSES = (i, h) => lissage(C.passage[0], C.passage[1], bruit(i, h, 1, 1))
export const FETES = (i, h) => {
  const c = (((bruit(i, h * 0.9, 0.7, 1) * 3 + 0.35 * h + U[i] * 1.2) % 5) + 5) % 5, n = Math.floor(c)
  return lissage(C.fetes[n], C.fetes[(n + 1) % 5], doux(c - n, 0.3, 0.7))
}
/** Deux teintes qui se mêlent (la carte d'un invité). */
export const deux = (a, b, s = 0) => (i, h) => lissage(a, b, bruit(i, h * 0.7, 1, s))
/** Un drapeau qui ondule doucement : `p`, l'image de `l` × `m` points, `pas` nombres par point (RVBA ou RVB). */
export const DRAPEAU = (p, l, m, pas = 4) => (i, h) => {
  const u = borne(U[i] + 0.012 * S(T * (V[i] * 1.1 + h * 0.35))), v = borne(V[i] + 0.05 * S(T * (U[i] * 1.3 - h * 0.4)))
  const k = (Math.min(m - 1, Math.floor(lireJuste(v, 16 / 9)[0] * m)) * l + Math.min(l - 1, Math.floor(u * l))) * pas, o = 0.82 + 0.18 * S(T * (U[i] * 1.3 - h * 0.4) + 1)
  return [Math.max(34, p[k] * o), Math.max(30, p[k + 1] * o), Math.max(38, p[k + 2] * o)]
}
/** Les tailles : des vagues avec des creux, ou l'écran presque plein. */
export const VAGUES = (i, h) => E.mouvement.creux + E.mouvement.plein * doux(houle(i, h * 0.8), 0.2, 0.9)
export const PLEIN = (i, h) => 0.62 + 0.5 * E.mouvement.plein * doux(houle(i, h * 1.1, 1.2), 0.1, 0.9)
/** Le mouvement du décor (`mouvement.style` de l'habillage), de 0 à 1. */
function houle(i, t, k = 1, s = 0) {
  const m = E.mouvement, h = t * m.vitesse, u = U[i], v = V[i]
  if (m.style === 'diagonale') return 0.12 * bruit(i, h, k, s) + 0.44 + 0.44 * S(T * (k * (1.5 * u + 0.85 * v) - 0.24 * h) + s)
  if (m.style === 'pluie') return 0.3 * bruit(i, h, k, s) + 0.35 + 0.35 * S(T * (k * 1.6 * v - 0.3 * h + 0.35 * S(17 * u)) + s)
  if (m.style === 'spirale') return 0.12 * bruit(i, h, k, s) + 0.44 + 0.44 * S(2 * Math.atan2(v - 0.5, (u - 0.5) * 1.78) + T * (1.6 * k * R[i] - 0.24 * h) + s)
  if (m.style === 'pulsation') return 0.3 * bruit(i, h, k, s) + 0.35 + 0.35 * S(T * (0.5 * h - 0.9 * k * R[i]) + s)
  return bruit(i, h, k, s)
}

// 1.69.1 (demande du propriétaire du 29/12/2026) : les cœurs suivent le bord d'une photo découpée, creux et pointe compris (avant : un ovale
// autour, et du noir dans les coins). La distance au tracé, en parts de la photo, négative dedans, calculée une fois par habillage.
let ecarts = null
const N_D = 72, BORD_D = 0.4
function champDecoupe() {
  const p = points(E.decoupe.trace).map(([x, y]) => [x / 100, y / 100]), c = new Float32Array((N_D + 1) ** 2)
  for (let j = 0; j <= N_D; j++) for (let i = 0; i <= N_D; i++) {
    const x = (i / N_D) * (1 + 2 * BORD_D) - BORD_D, y = (j / N_D) * (1 + 2 * BORD_D) - BORD_D
    let d = Infinity, dedans = false
    for (let k = 0, q = p.length - 1; k < p.length; q = k++) {
      const [ax, ay] = p[q], [bx, by] = p[k], dx = bx - ax, dy = by - ay, u = borne(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1))
      d = Math.min(d, Math.hypot(x - ax - u * dx, y - ay - u * dy))
      if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) dedans = !dedans
    }
    c[j * (N_D + 1) + i] = dedans ? -d : d
  }
  return c
}
/** À quelle distance du bord d'une photo est le point (u, v), 0 à 1 sur elle. */
export function ecartDecoupe(u, v) {
  ecarts ??= champDecoupe()
  const k = N_D / (1 + 2 * BORD_D), x = (u + BORD_D) * k, y = (v + BORD_D) * k
  if (x < 0 || y < 0 || x >= N_D || y >= N_D) return BORD_D
  const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, q = j * (N_D + 1) + i, c = ecarts
  return (c[q] * (1 - a) + c[q + 1] * a) * (1 - b) + (c[q + N_D + 1] * (1 - a) + c[q + N_D + 2] * a) * b
}

/** La place laissée aux textes : 0 au milieu d'une clairière, 1 dehors. `trous` : [{ x, y, l, h, droit }] en parts de l'écran ;
 * `droit` : un rectangle (un tableau) ; `serre` : une ligne de texte, au plus près ; `rond` ; `o` : de 0 (rien) à 1 ; sinon une forme douce qui déborde un peu. */
export function ecartement(i, trous) {
  let k = 1
  for (const t of trous) {
    let d = 1
    const X = Math.abs(U[i] - t.x - t.l / 2) * 1920, Y = Math.abs(V[i] - t.y - t.h / 2) * 1080, l = t.l * 960, m = t.h * 540
    if (t.serre) { const b = Math.max(m, 30); if (X - l < 54 && Y - b < 54) d = doux(Math.hypot(Math.max(X - l, 0), Math.max(Y - b, 0)), 12, 54) }        // 1.58 : au plus près d'une ligne de texte
    else if (t.rond) { if (X - l < 60 && Y - m < 60) d = doux(ecartDecoupe((U[i] - t.x) / t.l, (V[i] - t.y) / t.h) * 2 * Math.min(l, m), 5, 27) }          // une photo découpée : au plus près de son bord (1.69.1)
    else if (t.droit) d = doux(Math.hypot(Math.max(X - l, 0), Math.max(Y - m, 0)), 4, 50)
    else {
      const a = l * 1.1 + 30, b = m * 1.16 + 34, n = ((X / a) ** 2.7 + (Y / b) ** 2.7) ** (1 / 2.7)
      d = doux((n - 1) * Math.min(a, b + 90), -8, 150)
    }
    k = Math.min(k, 1 - (t.o ?? 1) * (1 - d))
  }
  return k
}

/** Le décor commun. `ondes` : le temps écoulé (s) depuis chaque coup ; `or` : elles dorent au lieu de blanchir ; `fond` : la
 * lumière entre les cœurs (plus forte pendant le dévoilement : la Sync Box recopie le bord de l'image sur les lampes). */
export function champTrame(ch, h, { couleur = ATTENTE, taille = VAGUES, trous = [], ondes = [], or = false, fond = E.decor.lumiere, vif = false, scene = '', sujet = null, prec = null, part = 1, tour = null, serti = null, ouvre = null } = {}) {
  vif = vif && !!C.vif
  if (enMonde()) {                                       // 1.51 : une édition a son dessin à elle : elle reçoit ce que l'écran raconte, pas la grille
    ch.sujet = sujet ?? (couleur.image ? { type: 'drapeau', image: couleur.image, force: 1, dose: 0 } : { type: 'calme', couleur, propre: couleur === ATTENTE || couleur === ROSES ? 0 : 0.85 })
    ch.trous = trous; ch.h = h; ch.vif = vif; ch.prec = prec && { trous, ...prec }; ch.part = part; ch.serti = serti; ch.ouvre = ouvre
    return ch
  }
  const vives = ondes.filter((k) => k > 0 && k < 3), clair = or ? [255, 236, 180] : [255, 255, 255]
  for (let i = 0; i < CASES; i++) {
    const k = vif && E.decor.nom === 'colonnes' ? 1 : ecartement(i, trous), c = couleur(i, h)
    let z = taille(i, h), w = 0
    for (const v of vives) { const o = onde(R[i], v); z += 0.8 * o; w += 0.55 * o }
    ch.taille[i] = z * k * (tour ? tour.place[i] : 1)
    for (let x = 0; x < 3; x++) ch.couleur[i * 3 + x] = melange(C.clairiere[x], melange(c[x], clair[x], borne(w)), k)
  }
  ch.fond = fond; 
  return ch
}

export const PASSAGE_S = 0.9
/** L'écran d'avant devient celui d'après : une onde part du centre, chaque cœur change à son passage. `age` : secondes depuis
 * le changement ; `vite` : sur un temps fort de la musique. Modifie `apres`. */
export function passer(avant, apres, age, vite = false) {
  if (age >= PASSAGE_S || !avant) return apres
  if (enMonde()) { if (avant.sujet && !apres.prec) { apres.prec = { ...avant, prec: null, part: 1 }; apres.part = borne(age / (vite ? 0.4 : 0.6)) } return apres }
  const d = Math.max(0, age) * (vite ? 2.6 : 1.7), D = distances()
  for (let i = 0; i < CASES; i++) {
    const m = doux(d - D[i], -0.02, 0.05), e = cloche(D[i] - d, 0.07) * 0.45 * (1 - age / PASSAGE_S)
    apres.taille[i] = melange(avant.taille[i], apres.taille[i], m) + e * Math.max(0.35, Math.min(1, apres.taille[i] * 1.5))
    for (let x = 0; x < 3; x++) apres.couleur[i * 3 + x] = melange(avant.couleur[i * 3 + x], apres.couleur[i * 3 + x], m)
  }
  const f = (z) => (Array.isArray(z) ? 0.12 : z)
  if (!Array.isArray(apres.fond)) apres.fond = melange(f(avant.fond), apres.fond, borne(age / 0.6))
  return apres
}
// la forme du passage d'un écran à l'autre (`decor.passage_forme`) : pour chaque case, quand elle change (0 : tout de suite, 1 : à la fin)
const PASSAGES = {
  onde: null,
  balayage: () => { const p = new Float32Array(CASES); for (let i = 0; i < CASES; i++) { const y = Math.floor(i / GL); p[i] = 0.62 * U[i] + 0.12 * V[i] + 0.3 * (((y * 7919) % 13) / 13) } return p },
  colonnes: () => { const p = new Float32Array(CASES); for (let i = 0; i < CASES; i++) p[i] = 0.55 * (1 - V[i]) + 0.45 * (Math.floor((i % GL) / 2) / (GL / 2)); return p },
}
const faites = {}
function distances() { const n = E.decor.passage_forme; return PASSAGES[n] ? (faites[n] ??= PASSAGES[n]()) : R }
export const copier = (ch) => ({ ...ch, taille: ch.taille.slice(), couleur: ch.couleur.slice() })

/** Une hauteur qui monte depuis le bas : de 0 (rien) à 1 (tout l'écran) ; le bord ondule. Positif : la case est couverte. */
export const monte = (i, h, n) => n - (1 - V[i]) + 0.012 * S(T * (U[i] * 2.5 - h * 0.8))
/** 1.50 (demande du propriétaire du 25/12/2026) : la remontée du dernier pays. Son drapeau est entier dès le premier point, tout en
 * bas, sur 3 rangées de cœurs, puis 4, 5, 6… jusqu'à 14 : toujours sous le texte, donc jamais caché. */
export const RANGEES = [3, 14]
export const rangeesDe = (points, maxi) => Math.round(RANGEES[0] + (RANGEES[1] - RANGEES[0]) * borne(points / maxi))
/** La rangée d'une case, 0 tout en bas. */
export const rangeeDe = (i) => GH - 1 - Math.floor(i / GL)
/** Où lire l'image pour une case d'un drapeau de `n` rangées posé en bas : sa hauteur (0 en haut, 1 en bas), ou -1 au-dessus de
 * lui. Peu de rangées et en nombre pair : les deux du milieu se rapprochent du centre, sinon la croix d'un drapeau disparaît. */
export function hautDrapeau(i, n) {
  const y = rangeeDe(i)
  if (y >= n) return -1
  const v = 1 - (y + 0.5) / n, e = v - 0.5
  return n % 2 === 0 && Math.abs(e) < 0.75 / n ? 0.5 + Math.sign(e) * Math.min(0.06, Math.abs(e)) : v
}
export const uCase = (i) => U[i]
export const vCase = (i) => V[i]
export const rCase = (i) => R[i]
export const vague = bruit
export { doux as adoucir }

/** Le podium : trois marches de cœurs (centre, sommet, retard en s : la troisième d'abord, le vainqueur en dernier). Les noms sont
 * posés par la page aux mêmes places (parts de l'écran). */
export const MARCHES = [{ x: 0.5, haut: 0.26, dans: 2 }, { x: 10 / 48, haut: 0.43, dans: 1.2 }, { x: 38 / 48, haut: 0.56, dans: 0.4 }]
export const MARCHE_L = 0.25        // 12 colonnes ; 1.50 (demande du propriétaire du 26/12/2026) : deux colonnes entre deux marches ; 1.69.2 : dorées, comme tout le tour
/** La marche qui couvre une case, `s` secondes après l'arrivée du podium : [rang, u, v] dans la marche, ou null : autour, au-dessus et entre
 * les marches, tout est en cœurs dorés (1.69.2, demande du propriétaire du 30/12/2026 ; avant : le vide au-dessus et entre elles). */
export function marcheDe(i, s) {
  for (let k = 0; k < MARCHES.length; k++) {
    const { x, haut, dans } = MARCHES[k]
    if (Math.abs(U[i] - x) > MARCHE_L / 2) continue
    return V[i] > 1 - (1 - haut) * doux(s, dans, dans + 0.6) ? [k, (U[i] - x) / MARCHE_L + 0.5, (V[i] - haut) / (1 - haut)] : null
  }
  return null
}

/** Le « 12 » dessiné en cœurs (les traits du logo, sur 48 × 27 cases). `document` seulement ici. */
let le12 = null
export function masque12() {
  if (le12) return le12
  const c = Object.assign(document.createElement('canvas'), { width: GL * 8, height: GH * 8 }), g = c.getContext('2d', { willReadFrequently: true })
  g.strokeStyle = '#fff'; g.lineWidth = 10; g.lineCap = g.lineJoin = 'round'
  g.setTransform(1.62, 0, 0, 1.62, 192 - 61 * 1.62, 87 - 52 * 1.62)
  g.stroke(new Path2D('M28 34l15-11v60')); g.stroke(new Path2D('M62 38c0-9.5 7-16 16-16s16 6.5 16 15.5c0 7.5-4.5 12.5-12.5 20L62 82h33'))
  const d = g.getImageData(0, 0, c.width, c.height).data
  le12 = new Uint8Array(CASES)
  for (let i = 0; i < CASES; i++) {
    let n = 0
    for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) n += d[((Math.floor(i / GL) * 8 + y) * c.width + (i % GL) * 8 + x) * 4 + 3]
    le12[i] = n / 64 / 255 > 0.36 ? 1 : 0
  }
  return le12
}

/** La forme des photos (`decoupe` de l'habillage) : le tracé (0 à 100) et son `clip-path` ; `MOTIF_SVG` : le motif du décor. */
/** 1.67 (demande du propriétaire du 29/12/2026) : les cœurs au plus près d'une image détourée. `peindre(g)` la dessine en 1920 × 1080.
 * `dedans` : 1 si le cœur de la case est sur l'image (elle, dite en cœurs) ; `place` : de 0 (il la toucherait) à 1 (toute sa taille), le
 * cœur rapetisse en s'approchant. */
export function contour(peindre) {
  const e = 4, L = 1920 / e, H = 1080 / e, c = Object.assign(document.createElement('canvas'), { width: L, height: H }), g = c.getContext('2d', { willReadFrequently: true })
  g.scale(1 / e, 1 / e); peindre(g)
  const d = g.getImageData(0, 0, L, H).data, plein = (x, y) => x >= 0 && y >= 0 && x < L && y < H && d[(y * L + x) * 4 + 3] > 110
  const bords = []
  for (let y = 0; y < H; y++) for (let x = 0; x < L; x++) if (plein(x, y) && !(plein(x - 1, y) && plein(x + 1, y) && plein(x, y - 1) && plein(x, y + 1))) bords.push(x, y)
  const dedans = new Uint8Array(CASES), place = new Float32Array(CASES).fill(1), l = L / GL, m = H / GH
  for (let i = 0; i < CASES; i++) {
    const cx = ((i % GL) + 0.5) * l, cy = (Math.floor(i / GL) + 0.5) * m
    let n = 0, t = Infinity
    for (let y = Math.floor(cy - m / 2); y < cy + m / 2; y++) for (let x = Math.floor(cx - l / 2); x < cx + l / 2; x++) n += plein(x, y)
    dedans[i] = n / (l * m) > 0.5 ? 1 : 0
    for (let k = 0; k < bords.length; k += 2) t = Math.min(t, (bords[k] - cx) ** 2 + (bords[k + 1] - cy) ** 2)
    // un cœur entier tient dans sa case (40 px) : il lui faut 24 px jusqu'au bord de l'image, en bas de 9 px il n'est plus là
    place[i] = plein(Math.floor(cx), Math.floor(cy)) ? 0 : borne((Math.sqrt(t) * e - 4) / 22) * (Math.sqrt(t) * e > 9)
  }
  return { dedans, place }
}

export let COEUR_SVG = '', MOTIF_SVG = '', COEUR_CSS = ''
suivre(() => { ecarts = null; COEUR_SVG = E.decoupe.trace; MOTIF_SVG = E.motif.trace; COEUR_CSS = decoupeCss(COEUR_SVG) })
/** Les deux teintes d'un prénom (photo absente, écran d'un invité) : toujours les mêmes, vives. */
export const teintes = (prenom) => { let h = 0; for (const c of prenom || '') h = (h * 31 + c.charCodeAt(0)) % 9973; return E.invites[h % E.invites.length] }
export const enRvb = rvb
