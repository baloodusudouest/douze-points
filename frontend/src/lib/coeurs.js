// 1.44 (demande du propriétaire du 24/12/2026, propositions filmées et choisies par lui) : la trame de cœurs. Une grille de
// 48 × 27 cœurs qui ne bougent jamais : seules leur taille et leur couleur changent. 1.48 : le décor de tous les écrans de la télé. Calcul pur (`champ…`), puis un peintre sur un canvas.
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
export const nouveauChamp = () => ({ taille: new Float32Array(CASES), couleur: new Float32Array(CASES * 3), fond: 0.1 })

const FETE = [[255, 40, 150], [255, 30, 50], [60, 220, 215], [90, 95, 255], [255, 196, 60]]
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
  const c = chiffreA(t), k = calme ? 0.99 : Math.min(0.999, Math.max(0, t) - (5 - c)), neuf = CHIFFRES[c], vieux = CHIFFRES[c + 1]
  const r1 = front(k), r2 = front(k - 0.24), b = calme ? 0.4 : pouls(k)
  const bat = calme ? 0 : 0.05 * Math.exp(-k / 0.1) + (k > 0.24 ? 0.03 * Math.exp(-(k - 0.24) / 0.12) : 0)
  for (let i = 0; i < CASES; i++) {
    const passe = calme ? 1 : doux(r1 - R[i], -0.015, 0.015), avant = vieux ? vieux[i] : 0
    const blanc = neuf[i] * passe + avant * (1 - passe)
    const e1 = calme || k > 0.85 ? 0 : cloche(R[i] - r1, 0.055), e2 = calme || k <= 0.24 ? 0 : cloche(R[i] - r2, 0.05)
    ch.taille[i] = Math.min(1.38, (blanc > 0.5 ? 1.02 : 0.5 + 0.16 * bruit(i, h)) * (1 + bat) + e1 * (neuf[i] !== avant ? 0.5 : 0.38) + e2 * 0.26)
    ch.couleur[i * 3] = melange(204 + 51 * Math.min(1, e1 + e2), BLANC[0], blanc)
    ch.couleur[i * 3 + 1] = melange(13, BLANC[1], blanc)
    ch.couleur[i * 3 + 2] = melange(23, BLANC[2], blanc)
  }
  const l = 255 * (0.12 + 0.34 * b)
  ch.fond = [l, l * 0.05, l * 0.08]
  return ch
}

/** Un peintre pour un canvas : peindre(champ). `document` et `Path2D` seulement ici. */
export function peintreCoeurs(toile) {
  const g = toile.getContext('2d'), cx = toile.width / GL, cy = toile.height / GH
  const coeur = new Path2D('M0,.94C-.35,.6 -.97,.22 -.97,-.32C-.97,-.68 -.7,-.86 -.47,-.86C-.24,-.86 -.08,-.72 0,-.5C.08,-.72 .24,-.86 .47,-.86C.7,-.86 .97,-.68 .97,-.32C.97,.22 .35,.6 0,.94Z')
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
      const q = Math.min(1.4, taille[i]) * cx / 2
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
export const AU_FOND = [92, 26, 66]                       // la couleur d'une clairière, adoucie par `fond`
const lissage = (a, b, k) => [melange(a[0], b[0], k), melange(a[1], b[1], k), melange(a[2], b[2], k)]
/** Les couleurs : (case, heure) → [r, v, b]. */
export const ATTENTE = (i, h) => {
  const a = doux(bruit(i, h * 0.5, 0.8, 2), 0.35, 0.7), b = doux(bruit(i, h * 0.6, 0.9, 5), 0.72, 0.9)
  return [melange(255, 60, b), melange(melange(25, 40, a), 225, b), melange(melange(45, 150, a), 215, b)]
}
export const DORE = (i, h) => { const a = bruit(i, h * 0.8, 1, 3); return [255, melange(150, 215, a), melange(20, 110, a)] }
export const ROSES = (i, h) => { const a = bruit(i, h, 1, 1); return [melange(255, 215, a), melange(20, 30, a), melange(90, 160, a)] }
export const FETES = (i, h) => {
  const c = (((bruit(i, h * 0.9, 0.7, 1) * 3 + 0.35 * h + U[i] * 1.2) % 5) + 5) % 5, n = Math.floor(c)
  return lissage(FETE[n], FETE[(n + 1) % 5], doux(c - n, 0.3, 0.7))
}
/** Deux teintes qui se mêlent (la carte d'un invité). */
export const deux = (a, b, s = 0) => (i, h) => lissage(a, b, bruit(i, h * 0.7, 1, s))
/** Un drapeau qui ondule doucement : `p`, l'image de `l` × `m` points, `pas` nombres par point (RVBA ou RVB). */
export const DRAPEAU = (p, l, m, pas = 4) => (i, h) => {
  const u = borne(U[i] + 0.012 * S(T * (V[i] * 1.1 + h * 0.35))), v = borne(V[i] + 0.05 * S(T * (U[i] * 1.3 - h * 0.4)))
  const k = (Math.min(m - 1, Math.floor(v * m)) * l + Math.min(l - 1, Math.floor(u * l))) * pas, o = 0.82 + 0.18 * S(T * (U[i] * 1.3 - h * 0.4) + 1)
  return [Math.max(34, p[k] * o), Math.max(30, p[k + 1] * o), Math.max(38, p[k + 2] * o)]
}
/** Les tailles : des vagues avec des creux, ou l'écran presque plein. */
export const VAGUES = (i, h) => 0.15 + doux(bruit(i, h * 0.8), 0.2, 0.9)
export const PLEIN = (i, h) => 0.62 + 0.5 * doux(bruit(i, h * 1.1, 1.2), 0.1, 0.9)

/** La place laissée aux textes : 0 au milieu d'une clairière, 1 dehors. `trous` : [{ x, y, l, h, droit }] en parts de l'écran ;
 * `droit` : un rectangle serré (un tableau), sinon une forme douce qui déborde un peu. */
export function ecartement(i, trous) {
  let k = 1
  for (const t of trous) {
    const X = Math.abs(U[i] - t.x - t.l / 2) * 1920, Y = Math.abs(V[i] - t.y - t.h / 2) * 1080, l = t.l * 960, m = t.h * 540
    if (t.droit) k = Math.min(k, doux(Math.hypot(Math.max(X - l, 0), Math.max(Y - m, 0)), 4, 70))
    else {
      const a = l * 1.1 + 30, b = m * 1.16 + 34, n = ((X / a) ** 2.7 + (Y / b) ** 2.7) ** (1 / 2.7)
      k = Math.min(k, doux((n - 1) * Math.min(a, b + 90), -8, 150))
    }
  }
  return k
}

/** Le décor commun. `ondes` : le temps écoulé (s) depuis chaque coup ; `or` : elles dorent au lieu de blanchir ; `fond` : la
 * lumière entre les cœurs (plus forte pendant le dévoilement : la Sync Box recopie le bord de l'image sur les lampes). */
export function champTrame(ch, h, { couleur = ATTENTE, taille = VAGUES, trous = [], ondes = [], or = false, fond = 0.2 } = {}) {
  const vives = ondes.filter((k) => k > 0 && k < 3), clair = or ? [255, 236, 180] : [255, 255, 255]
  for (let i = 0; i < CASES; i++) {
    const k = ecartement(i, trous), c = couleur(i, h)
    let z = taille(i, h), w = 0
    for (const v of vives) { const o = onde(R[i], v); z += 0.8 * o; w += 0.55 * o }
    ch.taille[i] = z * k
    for (let x = 0; x < 3; x++) ch.couleur[i * 3 + x] = melange(AU_FOND[x], melange(c[x], clair[x], borne(w)), k)
  }
  ch.fond = fond
  return ch
}

export const PASSAGE_S = 0.9
/** L'écran d'avant devient celui d'après : une onde part du centre, chaque cœur change à son passage. `age` : secondes depuis
 * le changement ; `vite` : sur un temps fort de la musique. Modifie `apres`. */
export function passer(avant, apres, age, vite = false) {
  if (age >= PASSAGE_S || !avant) return apres
  const d = Math.max(0, age) * (vite ? 2.6 : 1.7)
  for (let i = 0; i < CASES; i++) {
    const m = doux(d - R[i], -0.02, 0.05), e = cloche(R[i] - d, 0.07) * 0.45 * (1 - age / PASSAGE_S)
    apres.taille[i] = melange(avant.taille[i], apres.taille[i], m) + e * Math.max(0.35, Math.min(1, apres.taille[i] * 1.5))
    for (let x = 0; x < 3; x++) apres.couleur[i * 3 + x] = melange(avant.couleur[i * 3 + x], apres.couleur[i * 3 + x], m)
  }
  const f = (z) => (Array.isArray(z) ? 0.12 : z)
  if (!Array.isArray(apres.fond)) apres.fond = melange(f(avant.fond), apres.fond, borne(age / 0.6))
  return apres
}
export const copier = (ch) => ({ taille: ch.taille.slice(), couleur: ch.couleur.slice(), fond: ch.fond })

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
export const MARCHE_L = 0.25        // 12 colonnes ; 1.50 (demande du propriétaire du 26/12/2026) : deux colonnes sombres entre deux marches
/** La marche qui couvre une case, `s` secondes après l'arrivée du podium : [rang, u, v] dans la marche, 'vide' (pas encore montée), 'allee' (entre deux marches : les
 * drapeaux voisins ne se mélangent pas), ou null. */
export function marcheDe(i, s) {
  for (let k = 0; k < MARCHES.length; k++) {
    const { x, haut, dans } = MARCHES[k]
    if (Math.abs(U[i] - x) > MARCHE_L / 2) continue
    return V[i] > 1 - (1 - haut) * doux(s, dans, dans + 0.6) ? [k, (U[i] - x) / MARCHE_L + 0.5, (V[i] - haut) / (1 - haut)] : 'vide'
  }
  return V[i] > MARCHES[0].haut && Math.abs(U[i] - 0.5) < 0.3 ? 'allee' : null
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

/** Un cœur en CSS (photos, cartes) : `clip-path`, et le même tracé en SVG (0 à 100). */
export const COEUR_SVG = 'M50 97C32 79 1 60 1 33C1 14 15 5 27 5C38 5 46 12 50 24C54 12 62 5 73 5C85 5 99 14 99 33C99 60 68 79 50 97Z'
const courbe = ([x0, y0], [x1, y1, x2, y2, x3, y3], t) => {
  const s = 1 - t, f = (a, b, c, d) => s ** 3 * a + 3 * s * s * t * b + 3 * s * t * t * c + t ** 3 * d
  return [f(x0, x1, x2, x3), f(y0, y1, y2, y3)]
}
export const COEUR_CSS = (() => {
  const c = [[32, 79, 1, 60, 1, 33], [1, 14, 15, 5, 27, 5], [38, 5, 46, 12, 50, 24], [54, 12, 62, 5, 73, 5], [85, 5, 99, 14, 99, 33], [99, 60, 68, 79, 50, 97]]
  const p = []
  let de = [50, 97]
  for (const s of c) { for (let k = 1; k <= 10; k++) p.push(courbe(de, s, k / 10).map((x) => x.toFixed(1) + '%').join(' ')); de = [s[4], s[5]] }
  return `polygon(${p.join(', ')})`
})()
/** Les deux teintes d'un prénom (photo absente, écran d'un invité) : toujours les mêmes, vives. */
const TEINTES = [['#ff5aa8', '#8a1f6b'], ['#46c9d8', '#1b4f8a'], ['#ffb347', '#b23a2e'], ['#8f7bff', '#3a2a8f'], ['#ff6b6b', '#8a1f3b'], ['#5fd08a', '#17614f'], ['#ffd54a', '#a8541b']]
export const teintes = (prenom) => { let h = 0; for (const c of prenom || '') h = (h * 31 + c.charCodeAt(0)) % 9973; return TEINTES[h % TEINTES.length] }
export const enRvb = (c) => [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16))
