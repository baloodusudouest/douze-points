// 1.44 (demande du propriétaire du 24/12/2026, propositions filmées et choisies par lui) : la trame de cœurs. Une grille de
// 48 × 27 cœurs qui ne bougent jamais : seules leur taille et leur couleur changent. Les écrans : l'attente, la fin de l'ouverture, « Stop voting »,
// le compte à rebours et le podium ; ailleurs, le drapeau ondule (fond.js). Calcul pur (`champ…`), puis `dessiner` sur un canvas.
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

/** L'écran d'attente : des vagues rouges, roses et turquoise, le centre vide pour le « 12 ». `h` : l'heure (s). */
export function champAttente(ch, h) {
  for (let i = 0; i < CASES; i++) {
    const a = doux(bruit(i, h * 0.5, 0.8, 2), 0.35, 0.7), b = doux(bruit(i, h * 0.6, 0.9, 5), 0.72, 0.9)
    ch.couleur[i * 3] = melange(255, 60, b)
    ch.couleur[i * 3 + 1] = melange(melange(25, 40, a), 225, b)
    ch.couleur[i * 3 + 2] = melange(melange(45, 150, a), 215, b)
    ch.taille[i] = (0.15 + doux(bruit(i, h * 0.8), 0.2, 0.9)) * doux(R[i], 0.24, 0.62)
  }
  ch.fond = 0.1
  return ch
}

const FETE = [[255, 40, 150], [255, 30, 50], [60, 220, 215], [90, 95, 255], [255, 196, 60]]
/** 1.45 : « 12 points, la soirée », la fin de l'ouverture : des vagues de cœurs de toutes les couleurs autour du 12 et du nom de la
 * soirée. `s` : secondes depuis l'accord ; `ondes` : le temps écoulé depuis chaque coup ; une onde fait naître la trame. */
export function champFete(ch, s, ondes = []) {
  const vives = ondes.filter((k) => k > 0 && k < 3)
  for (let i = 0; i < CASES; i++) {
    // la couleur glisse d'une teinte à l'autre, en rubans qui tournent autour du centre
    const c = (((bruit(i, s * 0.9, 0.7, 1) * 3 + 0.35 * s + U[i] * 1.2) % 5) + 5) % 5, n = Math.floor(c), f = doux(c - n, 0.3, 0.7)
    const centre = Math.hypot((U[i] - 0.5) * (16 / 9) / 0.64, (V[i] - 0.52) / 0.42)       // le texte : une ellipse vide
    const bord = doux(centre, 0.8, 1.15)
    let z = (0.42 + 0.78 * doux(bruit(i, s * 1.6, 1.1), 0.1, 0.9)) * bord * doux(s * 1.9 - R[i], 0, 0.25), or = 0
    for (const k of vives) { const o = onde(R[i], k) * doux(centre, 0.75, 1.05); z += 0.85 * o; or += 0.9 * o }
    ch.taille[i] = z
    // le fond prend la couleur des cases : sombre derrière le texte
    for (let x = 0; x < 3; x++) ch.couleur[i * 3 + x] = (0.12 + 0.88 * bord) * melange(melange(FETE[n][x], FETE[(n + 1) % 5][x], f), [255, 236, 180][x], borne(or))
  }
  ch.fond = 0.34
  return ch
}

/** « Stop voting » et le podium : des cœurs aux couleurs de `rgba` (GL × GH), qui gonflent par vagues ; `ondes` : le temps
 * écoulé (s) depuis chaque départ d'une onde qui grossit et blanchit les cœurs. */
export function champCouleurs(ch, rgba, h, ondes = []) {
  const vives = ondes.filter((k) => k > 0 && k < 3)
  for (let i = 0; i < CASES; i++) {
    let z = 0.5 + 0.67 * doux(bruit(i, h * 1.3, 1.2), 0.1, 0.9), blanc = 0
    for (const k of vives) { const o = onde(R[i], k); z += 0.85 * o; blanc += 0.6 * o }
    ch.taille[i] = z
    for (let c = 0; c < 3; c++) ch.couleur[i * 3 + c] = melange(rgba[i * 4 + c], 255, borne(blanc))
  }
  ch.fond = 0.72
  return ch
}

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
