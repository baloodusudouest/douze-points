// L'heure de la soirée → la scène et son heure à elle. Les scènes ont leurs durées ; la musique calée par l'hôte a les siennes : on étire.
import { M } from './donnees.js'
const part = (s, a, b, d) => ((s - a) / Math.max(0.05, b - a)) * d
/** Le dévoilement : `s` (s) sur sa musique, `plan` de lib/fond.js (`planFond`). */
export function momentDevoilement(s, { rep, pays }, D) {
  const debut = pays[0]?.debut ?? rep.revelation
  if (s < rep.jury) return { m: M.stop, t: part(s, 0, rep.jury, 10) }
  if (s < rep.revelation) {
    if (D.avecJury && s < debut) return { m: M.jury, t: part(s, rep.jury, debut, 13) }
    if (!D.appels.length) return { m: M.fond, t: s - rep.jury }
    let k = Math.min(pays.length, D.appels.length) - 1
    while (k > 0 && pays[k].debut > s) k--
    return { m: M.public, t: (k + Math.min(0.999, Math.max(0, part(s, pays[k].debut, pays[k + 1]?.debut ?? rep.revelation, 1)))) * 4.1 }
  }
  if (s < rep.revelation + 6) return { m: M.rebours, t: s - rep.revelation }
  // les pays encore devant se montrent, puis la remontée part avec la musique
  if (s < rep.remontee) return { m: M.remontee, t: s - rep.remontee, ecrire: enLice(D, s - rep.revelation - 6, rep.remontee - s) }
  if (s < rep.victoire) return { m: M.remontee, t: part(s, rep.remontee, rep.victoire, 14.65) }
  if (s < rep.podium) return { m: M.vainqueur, t: part(s, rep.victoire, rep.podium, 5) }
  return { m: M.podium, t: tempsPodium(s - rep.podium, rep.fin - rep.podium) }
}
/** 1.84.2 : le podium des décors montre le vainqueur entre 4 et 6,2 s. Une musique plus courte que celle de l'appli accélère les arrivées :
 * il est là avant la moitié de l'écran, `duree` ; ensuite, l'allure normale. */
export function tempsPodium(u, duree) {
  const k = Math.max(1, 6.2 / (0.47 * Math.max(4, duree || 13.35)))
  return u < 7 / k ? u * k : 7 + u - 7 / k
}
/** « Encore en lice » : ceux qui ont déjà plus de points que le dernier pays, du plus proche au premier. */
const enLice = (D, a, reste) => (x, tx) => {
  const l = D.devant.slice(-8), q = Math.max(0, 1 - reste / 0.5)
  tx.T(l.length ? 'À rattraper' : 'Personne devant', 90, 130, 84, { al: 'g', p: a / 0.5, q })
  l.forEach((i, k) => { const p = D.pays[i], y = 240 + k * 82, u = (a - 0.4 - k * 0.12) / 0.4; if (u <= 0) return; x.save(); x.globalAlpha = Math.min(1, u) * (1 - q); tx.puce(p.code, 124, y, 50); tx.T(p.nom, 190, y, 58, { al: 'g', max: 560 }); tx.T(String(p.total), 880, y, 62, { al: 'd', c: '#ffc94a' }); x.restore() })
}
