// 1.62 (demande du propriétaire du 28/12/2026) : le « 12 » de la ville hôte. Le serveur dit lequel ({ id, ville } ou null ; 1.80 : `ville` est celle de la soirée, même quand le « 12 » est prêté par la capitale ; `douze_de` dans
// app/main.py) ; images : public/douze/<id>.webp (1100 × 663, fond transparent) et <id>-petit.webp. Sans ville connue : le « 12 » de l'appli.
import { contourDe, E, enMonde } from './habillage.js'

/** Celui de la soirée à l'écran, lu par Logo.svelte où qu'il soit. */
export const douze = $state({ id: '', ville: '' })
export function poserDouze(d) { if (douze.id !== (d?.id ?? '') || douze.ville !== (d?.ville ?? '')) Object.assign(douze, { id: d?.id ?? '', ville: d?.ville ?? '' }) }
export const srcDouze = (id, petit = false) => `/douze/${id}${petit ? '-petit' : ''}.webp`

const RAPPORT = 663 / 1100
/** Le logo entier : le « 12 », « points, la soirée » et la ville, sur la même largeur `l`. Rend sa hauteur (sans dessiner si `g` est nul). */
export function peindreDouze(g, img, ville, x, y, l) {
  const h12 = l * RAPPORT, sans = '"Inter Variable", Inter, system-ui, sans-serif', p = E.textes.police
  if (!g) return h12 + l * 0.39
  g.save(); g.textAlign = 'left'; g.textBaseline = 'alphabetic'
  g.drawImage(img, x, y, l, h12)
  // une ligne prend toute la largeur : la taille d'abord, jusqu'à `max`, puis l'espace entre les lettres
  const ligne = (mot, police, max, bas, couleur) => {
    g.letterSpacing = '0px'; g.font = police(100); const t = Math.min(max, (l / Math.max(1, g.measureText(mot).width)) * 100)
    g.font = police(t); const reste = l - g.measureText(mot).width, n = [...mot].length
    if (n > 1) g.letterSpacing = `${reste / (n - 1)}px`
    if (enMonde()) { g.save(); g.shadowBlur = 0; g.lineJoin = 'round'; g.lineWidth = t * 0.15; g.strokeStyle = contourDe(E); g.strokeText(mot, x, bas); g.restore() }
    g.fillStyle = couleur; g.fillText(mot, x, bas)
  }
  g.shadowColor = 'rgba(0,0,0,.55)'; g.shadowBlur = l * 0.02
  ligne('points, la soirée', (t) => `500 ${t}px ${sans}`, l * 0.115, y + h12 + l * 0.115, E.textes.or)
  ligne(ville, (t) => `${p.graisse} ${t}px "${p.famille}", ${sans}`, l * 0.27, y + h12 + l * 0.355, E.textes.texte)
  g.restore()
  return h12 + l * 0.39
}
