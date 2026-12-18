// 1.22 : la scène des faisceaux (carte embarquée, aucun réseau), dessinée au temps voulu : utilisée en direct par
// CarteFaisceaux (temps réel) et par le tournage du film (image par image). Un faisceau part de chaque pays de la soirée
// vers notre pays, aux couleurs de son drapeau ; à l'arrivée du dernier, notre pays s'illumine ; puis la carte plonge
// vers la France (`cadreFrance`).
import { cadre, projeter, interpoler, doux, calendrierFaisceaux, faisceaux, arrivee, PLONGEE_FRANCE, cadrePays } from './ouverture.js'
import { terres, faisceau, onde } from './dessinCarte.js'
import { dessinerMosaique, creditSatellite } from './satellite.js'

export { PLONGEE_FRANCE }   // 1.26 : la constante vit dans ouverture.js (minutage d'une minute pile)

// 1.26 : `fonds` (satellite.fondsFaisceaux) : les mosaïques Sentinel-2 sous les frontières ; null : la carte dessinée
export function creerSceneFaisceaux({ donnees, monde, cadreFrance, fonds = null }) {
  const liste = faisceaux(donnees, monde)
  const cible = monde.pays[donnees.notre_pays]?.c ?? arrivee(donnees, monde)
  const cadreEurope = cadrePays(donnees, monde)
  const cal = calendrierFaisceaux(liste.length)
  const allumes = new Set(liste.map((f) => f.code))
  const notre = donnees.notre_pays
  let fond = null, cleFond = ''

  // le fond (terres) du cadre fixe, dessiné une fois par taille : chaque image ne redessine que les faisceaux
  function fondFixe(L, H, rapport) {
    const cle = `${L}x${H}@${rapport}`
    if (fond && cleFond === cle) return fond
    fond = document.createElement('canvas')
    fond.width = Math.round(L * rapport)
    fond.height = Math.round(H * rapport)
    const g = fond.getContext('2d')
    g.setTransform(rapport, 0, 0, rapport, 0, 0)
    fondDe(g, cadreEurope, L, H, 0)
    cleFond = cle
    return fond
  }

  // le fond d'un cadre : la carte dessinée, ou les images satellite (la France, plus fine, par-dessus pendant la plongée)
  function fondDe(g, c, L, H, france) {
    if (!fonds) { terres(g, monde, c, L, H, { allumes, notre }); return }
    g.save()
    g.fillStyle = '#0b0a09'
    g.fillRect(0, 0, L, H)
    dessinerMosaique(g, fonds.pays, c, L, H)
    if (fonds.france && france > 0) dessinerMosaique(g, fonds.france, c, L, H, france)
    g.fillStyle = 'rgba(8, 6, 10, 0.3)'           // un voile : les faisceaux ressortent
    g.fillRect(0, 0, L, H)
    g.restore()
    terres(g, monde, c, L, H, { allumes, notre, remplir: false })
  }

  /** Dessine l'image du temps ms (0 → duree) dans g (déjà à l'échelle : L × H en pixels CSS, `rapport` pixels réels par
   * pixel CSS). */
  function dessiner(g, ms, L, H, rapport = 1) {
    const k = Math.max(0.6, Math.min(1.6, L / 1440))   // 1.24.2 : faisceaux à l'échelle de l'écran
    if (ms < cal.fin) {
      g.save()
      g.setTransform(1, 0, 0, 1, 0, 0)
      g.drawImage(fondFixe(L, H, rapport), 0, 0)
      g.restore()
      g.save()
      g.globalAlpha = Math.min(1, ms / 700)
      const b = projeter(cadreEurope, cible[0], cible[1], L, H)
      for (let i = 0; i < liste.length; i++) {
        const f = liste[i]
        const tt = (ms - cal.departs[i]) / cal.trajet
        if (tt <= 0) continue
        const a = projeter(cadreEurope, f.de[0], f.de[1], L, H)
        if (tt >= 1) faisceau(g, a, b, f.couleurs, 1, { traine: 1, alpha: 0.75, halo: 10, largeur: 4.5, k })
        else faisceau(g, a, b, f.couleurs, doux(tt) * 1.0001, { k })
        g.save(); g.globalCompositeOperation = 'lighter'; g.fillStyle = 'rgba(255, 245, 235, 0.85)'
        g.beginPath(); g.arc(a[0], a[1], 4.5 * k, 0, Math.PI * 2); g.fill(); g.restore()
      }
      if (ms > cal.arrivee - 300) onde(g, b, (ms - cal.arrivee + 300) / (cal.fin - cal.arrivee + 300), { rayon: 120 })
      g.restore()
    } else {
      const t = Math.min(1, (ms - cal.fin) / PLONGEE_FRANCE)
      const c = interpoler(cadreEurope, cadreFrance, doux(t))
      fondDe(g, c, L, H, doux(t))
      const b = projeter(c, cible[0], cible[1], L, H)
      for (const f of liste) {
        const a = projeter(c, f.de[0], f.de[1], L, H)
        faisceau(g, a, b, f.couleurs, 1, { traine: 1, alpha: 0.75 * (1 - t), halo: 10, largeur: 4.5, k })
      }
    }
  }

  function dessinerAvecCredit(g, ms, L, H, rapport = 1) {
    dessiner(g, ms, L, H, rapport)
    if (fonds) creditSatellite(g, L, H)
  }

  return { nombre: liste.length, duree: cal.fin + PLONGEE_FRANCE, dessiner: dessinerAvecCredit, cadrePays: cadreEurope }
}
