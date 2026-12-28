// 1.59 : le spectacle de l'écran en cours : un seul contexte 3D par page, gardé d'un moment à l'autre de la soirée (le recréer coûte
// deux à trois secondes). `etat.pret` : la 3D est là ; `etat.panne` : elle ne marche pas ici, les écrans habituels restent.
import { creerSpectacle } from './index.js'

/** `{ nom, pret, panne }` : lu par les écrans pour savoir qui dessine. */
export const etat = $state({ nom: '', pret: false, panne: '' })
let moteur = null, attente = null
// les tests d'écran dessinent en petit, sans carte graphique
const reglage = () => ({ largeur: 1280, samples: 4, ...(globalThis.__DOUZE_POINTS_SPECTACLE ?? {}) })

/** Le moteur d'une mise en scène, chargé une fois ; null si elle ne marche pas sur cet ordinateur. */
export function preparer(nom) {
  if (nom && etat.nom === nom && attente) return attente
  liberer()
  if (!nom) return Promise.resolve(null)
  Object.assign(etat, { nom, pret: false, panne: '' })
  const ici = (attente = creerSpectacle(nom, reglage()).then((m) => {
    if (attente !== ici) { m.detruire(); return null }
    moteur = m; etat.pret = true
    return m
  }).catch((e) => { if (attente === ici) casse(e?.message || String(e)); return null }))
  return ici
}
/** La 3D ne marche pas (ou trop lentement) : l'écran habituel, posé sur la photo du lieu, prend la suite jusqu'au prochain habillage. */
export function casse(pourquoi) {
  console.warn(`Décor en volume « ${etat.nom} » : ${pourquoi} ; retour aux écrans habituels`)
  etat.pret = false; etat.panne = pourquoi
  try { moteur?.detruire() } catch { /* contexte déjà perdu */ }
  moteur = null; attente = Promise.resolve(null)
}
export function liberer() {
  try { moteur?.detruire() } catch { /* contexte déjà perdu */ }
  moteur = null; attente = null
  Object.assign(etat, { nom: '', pret: false, panne: '' })
}
