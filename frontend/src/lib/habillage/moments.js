// 1.82 (maquette validée par le propriétaire le 01/01/2027) : les neuf pavés du déroulé et leurs 27 moments. `cle` : l'élément du serveur
// (GET /api/emissions) ; `scenes` : [l'écran de « Essayer sur cet appareil » (lib/MontrerAppli.svelte), sa vignette, son nom].
import { FILMS } from '../filmInvite.js'

export const PAVES = [
  { cle: 'attente', nom: 'Attente', quand: 'Le QR code, avant les invités', scenes: [['accueil', 'accueil', 'Accueil et QR code']] },
  { cle: 'ouverture', nom: "Arrivée d'un invité", quand: 'À chaque téléphone connecté', scenes: [['arrivee', 'arrivee', 'Une arrivée et sa carte']] },
  { cle: 'mode_emploi', nom: "Mode d'emploi", quand: 'Quand tout le monde est là', video: true, scenes: [['mode-emploi', '', "Mode d'emploi en chanson"]] },
  { cle: 'generique', nom: 'Générique', quand: "Juste après le mode d'emploi", video: true, scenes: [['generique', '', 'Le générique']] },
  { cle: 'hymne', nom: 'Hymne', quand: 'Les pays, puis les invités', scenes: [['hymne-titre', 'titre', 'Ce soir'], ['hymne-defile', 'defile', 'Le défilé des pays'], ['hymne-invites', 'invites', 'Les invités'],
    ['hymne-ensemble', 'ensemble', 'Tous ensemble'], ['hymne-douze', 'douze', 'Le 12']] },
  { cle: 'avant', nom: 'Avant le dévoilement', quand: "En boucle, jusqu'à ton départ", video: true, scenes: [['attente', '', 'Avant le dévoilement']] },
  { cle: 'devoilement', nom: 'Dévoilement', quand: 'De la fin des votes au podium', scenes: [['stop', 'stop', 'Fin des votes'], ['jury', 'jury', 'Les points du jury'], ['public', 'public', 'Les points du public'],
    ['compte', 'compte', 'Compte à rebours'], ['remontee', 'remontee', 'La remontée du dernier'], ['vainqueur', 'vainqueur', 'Le vainqueur'], ['podium', 'podium', 'Le podium'], ['notre-pays', 'notre-pays', 'Et notre pays ?']] },
  { cle: 'jumeaux', nom: 'Jumeaux de vote', quand: 'Après le podium', scenes: [['jumeaux', 'jumeaux', 'Les jumeaux de vote']] },
  { cle: 'telephones', nom: 'Sur les téléphones', quand: 'Toute la soirée, chez chaque invité', telephone: true,
    scenes: FILMS.map((f) => [`invite-${f.cle}`, f.cle, f.nom.replace(/^Invité : /, '').replace(/^./, (c) => c.toUpperCase())]) },
]
/** La vignette d'un moment dans un habillage fourni ; vide : un habillage de l'hôte n'en a pas. */
export const image = (habillage, vue) => (habillage?.groupe === 'perso' ? '' : `/moments/${habillage?.id || 'coeurs'}/${vue}.webp`)
export const imageTelephone = (vue) => `/moments/telephones/${vue}.webp`

/** Ce que dit une émission : « 2 manquent, dont 1 film à faire ». */
export function ditManques({ cle, manques, films }) {
  if (cle === 'repli') return 'Sert de secours'
  if (!manques) return 'Tout est prêt'
  const film = films ? (films === manques ? ` : ${films > 1 ? 'des films' : 'un film'} à faire` : `, dont ${films} film${films > 1 ? 's' : ''} à faire`) : ''
  return `${manques} manque${manques > 1 ? 'nt' : ''}${film}`
}

/** L'édition officielle d'une soirée : le lieu de son année, pour le concours Eurovision seulement (Asia, Junior… ont d'autres villes). */
export const officielDe = (lieux, { concours, annee } = {}) => (concours === 'Eurovision' ? lieux.find((l) => !l.concours && l.annee === Number(annee)) ?? null : null)

/** Les soirées qui ont déjà pris cet habillage, sans `sauf` (la soirée qu'on habille). Cœurs n'est jamais pris : c'est le repli de toutes. */
export const pris = (h, sauf = 0) => (h.id ? (h.soirees ?? []).filter((s) => s.id !== sauf) : [])
/** Ceux qui sont libres d'abord, les pris à la fin ; l'ordre du serveur dans chaque groupe. */
export const ranger = (tous, sauf = 0) => [...tous.filter((h) => !pris(h, sauf).length), ...tous.filter((h) => pris(h, sauf).length)]

/** L'image d'une carte de décor : celle de sa fiche (3D, photo) ; vide : son aperçu dessiné. */
export const carte = (h, lieux) => { const v = h && situer(h, lieux).vue; return v?.image ? `/modes/${v.image}.webp` : '' }

/** 1.85 (demande du propriétaire du 02/01/2027) : les familles de concours, au-dessus des modes. Une édition sans `concours` est de l'Eurovision. */
export const CONCOURS = [['', 'ESC'], ['asia', 'ESC Asia'], ['junior', 'ESC Junior'], ['intervision', 'Intervision']]
/** L'édition d'abord, le nom de l'habillage en petit : ['Burgas 2027', 'La houle']. Sans édition : ['Cœurs', '']. */
export const lieuDit = (l) => [l?.ville, l?.annee].filter(Boolean).join(' ')
export function nommer(h, lieux) { const { lieu, vue } = situer(h, lieux); return lieu ? [lieuDit(lieu), vue.nom] : [h.nom, ''] }

/** Le mode d'un habillage (« graphique », « volume », « photo », « perso ») et son lieu. */
export function situer(h, lieux) {
  if (h.groupe === 'perso') return { mode: 'perso', lieu: null, vue: null }
  for (const l of lieux) for (const m of ['graphique', 'volume', 'photo']) for (const v of l[m]) if (v.habillage === h.id) return { mode: m, lieu: l, vue: v }
  return { mode: 'graphique', lieu: null, vue: null }
}
