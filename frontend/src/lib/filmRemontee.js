// 1.86 : la remontée du dernier pays d'une édition, dessinée sur un canvas à l'heure voulue (devoilementCoeurs.js). Le dessin vient de
// Remontee.svelte, monté hors de la page ; ici, ses textes (la couronne, les deux lignes du bas) et la colonne de 2024, qui sont en HTML : mêmes
// places, mêmes tailles. Un changement de ces textes là-bas est à refaire ici.
import { depasse } from './dernier.js'
import Medaillon from './Medaillon.svelte'
import Remontee from './Remontee.svelte'
import { monterHors } from './monterHors.svelte.js'
import { peindreSvg } from './svgToile.js'

const W = 1920, H = 1080, vh = H / 100, vw = W / 100, SANS = '"Inter Variable", Inter, system-ui, sans-serif'
const BAS = ['cadres', 'houle', 'pistes', 'eventail', 'spirale', 'diamant', 'pont', 'vol', 'brasier', 'bulles', 'battement']            // `.dessous` plus bas
const SERRES = ['cadres', 'houle', 'pistes', 'eventail', 'onde', 'diamant', 'pont', 'vol', 'brasier', 'bulles', 'battement']              // `.feuillage` réduit
const DEGRADES = { froid: ['#5a1cc0', '#5a62e0', '#4cc5ec', '#8fd8a8', '#f7e61c', '#58a8e6', '#5a1cc0'], rose: ['#ff4be0', '#a05cf0', '#4cc5ec', '#58a8e6', '#8a4be8', '#d94be6', '#ff4be0'],
  chaud: ['#ff7b17', '#ff5a5a', '#ff4be0', '#ffa04a', '#f7e61c', '#ff9a3c', '#ff7b17'] }

/** Le repère d'un dessin de 100 × 100 posé en (x, y), de côté `c`, sur le canvas dont la matrice est `g`. */
const repere = (g, x, y, c) => g.getTransform().translate(x, y).scale(c / 100, c / 100)
/** Les médaillons qui entourent les photos des invités (PhotoCoeur.svelte), un par dessin. */
export function ornements(genre, { couleurs, images }) {
  const montes = new Map()
  return { dessiner(g, prenom, x, y, c, t, alpha) {
    const graine = (prenom || 'x').charCodeAt(0)
    if (!montes.has(graine)) montes.set(graine, monterHors(Medaillon, { genre, n: genre === 'collier' ? 18 : 9, r: genre === 'spirale' ? 47 : 45, graine, pousse: true }))
    peindreSvg(g, montes.get(graine).boite.querySelector('svg'), { base: repere(g, x, y, c), t, couleurs, images, alpha })
  }, detruire() { for (const m of montes.values()) m.detruire() } }
}

/** `o` : { genre, rangs, parId, totaux, dernier, tete, pasEntree, police, couleurs, images, drap(id), large(mot, px, f, poids), fonte(px, f, poids), cellule(f) (la largeur d'un chiffre, en em), monter (courbe), nuit, texte, or }.
 * `dessiner(x, e)` : x = { t (ms depuis les pays en lice), entree, ouvert (0 à 1), points, manque } ; e = { poser, ecrire, morceaux, trou }. */
export function creerFilmRemontee(o) {
  const { genre, rangs, parId, totaux, dernier, tete, pasEntree, couleurs, images, drap, large, fonte, police } = o, n = rangs.length
  const nom = (id) => parId[id].pays, tient = (mot, max, corps) => Math.min(corps, (max / Math.max(1, large(mot, 100, police))) * 100) 
  const prochainDe = (points) => rangs.filter((id) => totaux[id] > Math.round(points)).at(-1) ?? null
  if (genre === 'colonne') return { dessiner: colonnes, detruire() {} }
  const vue = monterHors(Remontee, { genre, rangs, parId, totaux, dernier, tete, entree: true, pasEntree, anime: true, points: 0, manque: 0, film: 0 })

  function dessiner({ t, entree, ouvert, points, manque }, { poser, ecrire, morceaux, trou }) {
    vue.poser({ entree, points, manque, film: ouvert })
    const [svg, medaillon] = vue.boite.querySelectorAll('svg')
    trou({ g: 4 * vw, d: 54 * vw, h: 8 * vh, b: 96 * vh, o: 0.45, droit: true })
    poser((g) => peindreSvg(g, svg, { base: g.getTransform(), t, couleurs, images }))
    const cx = 77.1 * vw, c = 58.8 * vh * (SERRES.includes(genre) ? 0.9 : 1), cy = (46.3 - 29.4 + 29.4) * vh
    poser((g) => peindreSvg(g, medaillon, { base: repere(g, cx - c / 2, cy - c / 2, c), t, couleurs, images }))
    const encre = genre === 'onde' ? '#0a0550' : o.texte, pyramide = genre === 'pyramide', milieu = pyramide ? cy + 9.5 * vh : cy
    if (entree) {
      const p = tient('Les pays', 430, 104), h = p * 1.04
      ecrire('Les pays', cx, milieu - h / 2, p, { c: encre }); ecrire('en lice', cx, milieu + h / 2, p, { c: encre })
    } else {
      const l = (pyramide ? 10 : 13.6) * vh, hd = l * 0.75, p = tient(nom(dernier), pyramide ? 330 : genre === 'diamant' ? 390 : 440, 118), hn = p * 1.04, nb = (pyramide ? 19 : 23) * vh, b = 0.4 * vh
      let y = milieu - (hd + hn + nb) / 2
      const y0 = y, im = drap(dernier)
      poser((g) => { g.fillStyle = encre; g.fillRect(cx - l / 2, y0, l, hd); if (im) { const L = l - 2 * b, h = hd - 2 * b, z = Math.max(L / 4, h / 3); g.save(); g.beginPath(); g.rect(cx - L / 2, y0 + b, L, h); g.clip(); g.drawImage(im, cx - 2 * z, y0 + hd / 2 - 1.5 * z, 4 * z, 3 * z); g.restore() } })
      trou({ g: cx - l / 2, d: cx + l / 2, h: y0, b: y0 + hd, o: 1, ligne: true }); y += hd
      ecrire(nom(dernier), cx, y + hn / 2, p, { c: encre }); y += hn
      ecrire(String(Math.round(points)), cx, y + nb / 2, nb, { c: encre, chiffres: true })
    }
    const X = 77.25 * vw; let y = (BAS.includes(genre) ? 81.5 : 79.5) * vh
    if (entree) { const p = 5.4 * vh; ecrire('Il reste un pays à appeler.', X, y + p * 0.75, p, { f: SANS }); return }
    const p = tient(`encore ${manque} points pour gagner`, 740, 58), q = 3.4 * vh, prochain = prochainDe(points)
    morceaux(manque > 0 ? [['encore ', o.texte], [String(manque), o.or], [manque > 1 ? ' points pour gagner' : ' point pour gagner', o.texte]] : [['en tête !', o.or]], X, y + p * 0.52, p, { f: police })
    y += p * 1.04 + 1.2 * vh
    if (prochain !== null && prochain !== tete) ecrire(`à dépasser : ${nom(prochain)}, ${totaux[prochain]}`, X, y + q * 0.75, q, { f: SANS })
    if (tete !== null && manque > 0) ecrire(`en tête : ${nom(tete)}, ${totaux[tete]}`, X, y + q * 2.25, q, { f: SANS, c: o.or })
  }

  // ---- 2024 : une colonne par pays (en HTML dans Remontee.svelte)
  function colonnes({ t, entree, ouvert, points, manque }, { poser }) {
    poser((g) => {
      const haut = Math.max(10, tete === null ? 0 : totaux[tete], points), hp = (v) => ((H - 236) * v) / haut, L = 620 * ouvert, l = (W - L) / Math.max(1, n), chiffres = Math.min(50, l * 0.58), petit = Math.min(64, l * 0.78), prochain = entree ? null : prochainDe(points)
      const passe = rangs.map((id) => depasse(points, totaux[id])), devant = passe.reduce((s, x) => s + 1 - x, 0)
      const bande = (x, y, lb, h, nom_, dec) => {                            // un dégradé de deux écrans de haut, qui descend en 9 s
        const d = ((((t + dec) / 9000) % 1) + 1) % 1, y0 = y + d * 2 * H, gr = g.createLinearGradient(0, y0 - 2 * H, 0, y0 + 2 * H), cs = DEGRADES[nom_]
        for (const k of [0, 1]) cs.forEach((c, i) => gr.addColorStop(Math.min(1, (k + i / (cs.length - 1)) / 2), c))
        g.fillStyle = gr; g.fillRect(x, y, lb, h)
      }
      const mot = (m, x, y, px, { f = police, poids, c = o.texte, al = 'left' } = {}) => { g.font = fonte(px, f, poids); g.fillStyle = c; g.textAlign = al; g.textBaseline = 'alphabetic'; const b = g.measureText('Hx'); g.fillText(m, x, y + (b.fontBoundingBoxAscent - b.fontBoundingBoxDescent) / 2) }
      const drapeau = (id, x, y, lg, bord) => { const im = drap(id); g.fillStyle = '#0c0612'; g.fillRect(x - bord, y - bord, lg + 2 * bord, lg * 0.75 + 2 * bord); if (im) g.drawImage(im, x, y, lg, lg * 0.75) }
      g.save(); g.fillStyle = o.nuit; g.fillRect(0, 0, W, H)
      rangs.forEach((id, k) => {
        const x = k * l + passe[k] * L, hc = Math.max(hp(totaux[id]), petit * 0.75 + 26), u = (t - (n - 1 - k) * pasEntree) / 500, y = H - hc + hc * (1 - o.monter(u))
        g.fillStyle = '#5a1cc0'; g.fillRect(x, y, l + 0.6, hc); bande(x, y, l + 0.6, hc, k >= 3 ? 'rose' : 'froid', k * 700)
        mot(String(totaux[id]), x + l / 2, y - 0.6 * vh - chiffres / 2, chiffres, { poids: 700, al: 'center', c: id === prochain ? o.or : o.texte })
        drapeau(id, x + l / 2 - petit / 2, y + hc - 1.3 * vh - petit * 0.75, petit, 2)
      })
      if (!entree && L > 0) {
        const x = devant * l, hc = hp(points), c = nom(dernier), p = tient(c, 560, 220), nb = tient('8'.repeat(String(totaux[dernier]).length), 560, 35 * vh), ld = 17.6 * vh, hd = ld * 0.75, y0 = H - 1 * vh - nb * 0.92 - p * 1.04 - hd
        const dedans = (encre) => { drapeau(dernier, x + 2.2 * vh, y0, ld, 0.3 * vh); mot(c, x + 2.2 * vh, y0 + hd + p * 0.52, p, { c: encre }); const v = String(Math.round(points)), cel = o.cellule(police) * nb; if (cel) [...v].forEach((q, i) => mot(q, x + 2.2 * vh + (i + 0.5) * cel, H - 1 * vh - nb * 0.46, nb, { c: encre, al: 'center' })); else mot(v, x + 2.2 * vh, H - 1 * vh - nb * 0.46, nb, { c: encre }) }
        g.save(); g.beginPath(); g.rect(x, 0, L, H); g.clip()
        g.fillStyle = o.nuit; g.fillRect(x, 0, L, H); dedans(o.texte)
        g.beginPath(); g.rect(x, H - hc, L, hc); g.clip()
        for (let k = 0; k < 10; k++) bande(x + (k * L) / 10, 0, L * 0.101, H, 'chaud', k * 600)
        dedans('#0c0612'); g.restore()
      }
      if (tete !== null) { const y = H - hp(totaux[tete]) - 0.275 * vh; g.strokeStyle = o.or; g.lineWidth = 0.55 * vh; g.setLineDash([1.1 * vh, 1.1 * vh]); g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); g.setLineDash([]) }
      const hb = 13.4 * vh, px = 7 * vh
      const plaque = (m) => { const ls = m.map(([x, q = 1, min = 0]) => Math.max(min, large(x, px * q, police, q > 1 ? 700 : 600))), tout = ls.reduce((a, b) => a + b, 0) + (m.length - 1) * 0.28 * px + 4.8 * vw; let X = W - tout; g.fillStyle = o.or; g.fillRect(X, 0, tout, hb); X += 2.4 * vw; m.forEach(([x, q = 1], i) => { mot(x, q > 1 ? X + ls[i] / 2 : X, hb / 2, px * q, { poids: q > 1 ? 700 : 600, c: '#0c0612', al: q > 1 ? 'center' : 'left' }); X += ls[i] + 0.28 * px }) }
      if (entree) { mot('Les pays en lice', 3.2 * vw, hb / 2, 8 * vh); plaque([['Il reste un pays à appeler.']]) }
      else {
        const q = 4.2 * vh, lignes = [...(tete !== null && manque > 0 ? [[`En tête : ${nom(tete)}, ${totaux[tete]}`, o.or]] : []), ...(prochain !== null && prochain !== tete ? [[`À dépasser : ${nom(prochain)}, ${totaux[prochain]}`, o.texte]] : [])]
        lignes.forEach(([m, c], i) => mot(m, 3.2 * vw, hb / 2 + (i - (lignes.length - 1) / 2) * q * 1.25, q, { poids: 600, c }))
        plaque(manque > 0 ? [['encore'], [String(manque), 1.35, 1.2 * 1.35 * px], ['pour gagner']] : [['en tête !']])
      }
      g.restore()
    })
  }
  return { dessiner, detruire: () => vue.detruire() }
}
