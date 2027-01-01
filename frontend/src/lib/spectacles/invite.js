// 1.79.1 : l'invité présenté dans l'ouverture : ses photos « carte postale », son prénom et son rôle, sans jamais rien poser sur son portrait.
// Le décor dit où est la place libre (`cotePhotos`) ; sans réponse, les photos restent en haut, au-dessus des têtes.
import { cl, sortie } from './outils.js'
const ANGLES = [-0.045, 0.035, 0.03, -0.04], CREME = '#fff6df', OR = '#ffc94a', BORD = 9, JEU = 24
const taille = (i) => [i?.naturalWidth || i?.width || 4, i?.naturalHeight || i?.height || 3]

/** Ranger des photos entières dans une zone, par rangs de même hauteur : le partage qui les montre le plus grand. Rend { x, y, l, h }
 * (le centre) par photo ; deux photos ne se touchent jamais, même penchées. */
export function ranger(photos, zone, plafond = 460) {
  const n = photos.length, marge = 2 * (BORD + JEU)
  let mieux = null
  for (let cols = 1; cols <= n; cols++) {
    const rangs = Math.ceil(n / cols), pas = zone.h / rangs, P = []
    let aire = 0
    for (let r = 0; r < rangs; r++) {
      const R = photos.slice(r * cols, (r + 1) * cols).map((img) => { const [l, h] = taille(img); return l / h }), somme = R.reduce((a, b) => a + b, 0)
      const h = Math.min(pas - marge, (zone.l - marge * R.length) / somme, plafond), jeu = Math.min(70, (zone.l - h * somme) / R.length)
      let x = zone.x + (zone.l - h * somme - jeu * R.length) / 2
      for (const q of R) { x += jeu / 2; P.push({ x: x + (h * q) / 2, y: zone.y + (r + 0.5) * pas, l: h * q, h }); x += h * q + jeu / 2; aire += h * h * q }
    }
    if (P.every((p) => p.h > 30) && (!mieux || aire > mieux.aire * 1.01)) mieux = { aire, P }
  }
  return mieux?.P ?? []
}
/** `u` : où en est chaque photo (0 à 1) ; `a` : secondes depuis l'arrivée de l'invité ; `fin` : 0 à 1, il s'en va. */
export function dessinerInvite(x, tx, spectacle, i, inv, photos, { u, a, fin }) {
  const c = spectacle.cotePhotos?.(i, photos.length) ?? { zone: { x: 60, y: 30, l: 1800, h: 400 }, role: [1860, 1010, 'd', 62] }, role = inv.jury ? 'Au jury' : 'Dans le public', ton = inv.jury ? OR : '#ffffff'
  ranger(photos, c.zone).forEach((p, j) => {
    const k = cl(u(j)), e = sortie(k), alpha = k * (1 - fin)
    if (alpha <= 0) return
    x.save(); x.globalAlpha *= alpha; x.translate(p.x, p.y - (1 - e) * 120); x.rotate(ANGLES[j % 4] * (3 - 2 * e))
    x.shadowColor = 'rgba(0,0,0,.55)'; x.shadowBlur = 26; x.shadowOffsetY = 8; x.fillStyle = CREME; x.fillRect(-p.l / 2 - BORD, -p.h / 2 - BORD, p.l + 2 * BORD, p.h + 2 * BORD)
    x.shadowColor = 'transparent'; x.imageSmoothingQuality = 'high'; x.drawImage(photos[j], -p.l / 2, -p.h / 2, p.l, p.h); x.restore()
  })
  if (c.nom) tx.T(inv.prenom, c.nom[0], c.nom[1], c.nom[3], { al: c.nom[2], p: a / 0.25, q: fin, max: c.nom[4] })
  // le décor donne déjà le prénom ; là où plusieurs invités restent à l'écran (`avecNom`), la ligne dit de qui sont les photos
  tx.T(c.avecNom ? `${inv.prenom}, ${role.toLowerCase()}` : role, c.role[0], c.role[1], c.role[3], { al: c.role[2], f: 2, p: (a - 0.1) / 0.25, q: fin, c: ton, max: 900 })
}
