// 1.28 (demandes du propriétaire du 19/12/2026) : l'hymne d'ouverture « United by Music » (son « hymne » de l'hôte), en quatre
// parties : ce soir (le nom et le logo de la soirée), défilé des drapeaux (un pays par mesure), les invités (photos
// « carte postale » autour du prénom, puis la photo de l'apéro « tous ensemble »), le 12.
// Repères mesurés sur le fichier du 19/12/2026 (1:39,6, environ 141 BPM) : énergie, basses, attaques.
// Le défilé garde chaque pays dans sa mesure ; les Big 5 et le pays hôte sont ensemble sur un seul écran, à la fin
// (1.40, planDefile).
// 1.53.2 (demande du propriétaire du 27/12/2026 : « le son saute ») : la musique n'est plus jamais coupée ni rallongée. Le défilé
// garde ses 88 temps ; ce sont les écrans qui se les partagent, chacun commence sur un temps (planDefile).

export const HYMNE_BASE = Object.freeze({
  duree: 99600,
  coups: [230, 880, 1560, 2000, 2640, 3640],          // les cuivres de l'ouverture
  titre: 3640,                                        // 1.28.4 : le nom de la soirée, sur le dernier coup de cuivres
  impact: 7050,                                       // 1.28.4 : le drapeau du pays hôte qui flotte (le nom avant)
  montee: 10510,                                      // le logo de la soirée : le coup de 10,51 s (1.28.3 ; 12,4 avant)
  // 1.30.1 : repères des écrans calés par le propriétaire sur la page « Calage de l'hymne » (19/12/2026)
  competition: 13928,                                 // « En compétition ce soir »
  drop: 17358,                                        // début du défilé (écran)
  finDefile: 54692,
  mesures: 22,                                        // mesures du défilé
  invites: { titre: 54692, cartes: 61375, finCartes: 81675, ensemble: 84925, fin: 93292 },
  // 1.28.3 : la partie des invités est un peu plus rapide (environ 142 BPM) : 12 mesures de 62,06 à 82,29 s
  mesuresInvites: 12,
  noir: 93292,
  accord: 95200,
  sting: 97130,
})
/** 1.31 : les repères joués : ceux de l'appli, ou ceux calés par l'hôte (Réglages › Calage de l'hymne). */
export const HYMNE = structuredClone(HYMNE_BASE)
export let MESURE = (HYMNE.finDefile - HYMNE.drop) / HYMNE.mesures       // 1697 ms : une mesure à l'écran

/** Les repères des écrans qu'on peut caler (ms), avec leur place dans HYMNE. */
export const CALABLES = ['cesoir', 'titre', 'impact', 'montee', 'competition', 'drop', 'finDefile', 'cartes', 'finCartes', 'ensemble', 'noir', 'accord', 'sting']
/** Les repères de l'appli, à plat (la forme de la page de calage et du réglage `hymne_reperes`). */
export function reperesDeBase() {
  const b = HYMNE_BASE
  return { coups: [...b.coups], cesoir: b.coups[0], titre: b.titre, impact: b.impact, montee: b.montee, competition: b.competition,
           drop: b.drop, finDefile: b.finDefile, cartes: b.invites.cartes, finCartes: b.invites.finCartes,
           ensemble: b.invites.ensemble, noir: b.noir, accord: b.accord, sting: b.sting }
}
/** 1.31 : applique des repères calés (objet à plat, ou null : ceux de l'appli). Les valeurs absentes ou fausses gardent
 * celles de l'appli. */
export function appliquerReperes(r) {
  Object.assign(HYMNE, structuredClone(HYMNE_BASE))
  const v = (k) => (r && Number.isFinite(r[k]) && r[k] >= 0 && r[k] <= HYMNE_BASE.duree ? Math.round(r[k]) : null)
  if (r && Array.isArray(r.coups) && r.coups.length && r.coups.every((c) => Number.isFinite(c) && c >= 0 && c < 20000)) HYMNE.coups = r.coups.map(Math.round)
  if (v('cesoir') != null) HYMNE.coups = [v('cesoir'), ...HYMNE.coups.filter((c) => c > v('cesoir'))]
  for (const k of ['titre', 'impact', 'montee', 'competition', 'drop', 'finDefile', 'noir', 'accord', 'sting']) if (v(k) != null) HYMNE[k] = v(k)
  for (const k of ['cartes', 'finCartes', 'ensemble']) if (v(k) != null) HYMNE.invites[k] = v(k)
  HYMNE.invites.titre = HYMNE.finDefile
  HYMNE.invites.fin = HYMNE.noir
  if (!(HYMNE.finDefile - HYMNE.drop > HYMNE.mesures * 500)) { HYMNE.drop = HYMNE_BASE.drop; HYMNE.finDefile = HYMNE_BASE.finDefile; HYMNE.invites.titre = HYMNE.finDefile }
  if (!(HYMNE.invites.finCartes > HYMNE.invites.cartes)) { HYMNE.invites.cartes = HYMNE_BASE.invites.cartes; HYMNE.invites.finCartes = HYMNE_BASE.invites.finCartes }
  MESURE = (HYMNE.finDefile - HYMNE.drop) / HYMNE.mesures
}
/** 1.40 : l'écran commun des Big 5 et du pays hôte dure de 2 à 4 mesures (3,4 à 6,8 s au tempo de l'hymne). */
export const GROUPE_MIN = 2, GROUPE_MAX = 4

/** Les cartons du défilé : [{ pays: [p], groupe, debut, temps }], en temps de la musique (quatre par mesure, 88 en tout).
 * 1.40 (demande du propriétaire du 23/12/2026) : un pays par mesure, puis tous les Big 5 et le pays hôte sur un seul écran, qui
 * prend les mesures laissées par les pays d'avant. 1.53.2 : plus ou moins de pays que de mesures : les écrans raccourcissent ou
 * durent, toujours sur un temps ; la musique reste entière. */
export function planDefile(pays) {
  const M = HYMNE.mesures
  const speciaux = pays.filter((p) => p.statut === 'big5' || p.statut === 'hote')
  const m = speciaux.length
  const cartons = (m >= 2 ? pays.filter((p) => !speciaux.includes(p)) : pays).map((p) => ({ pays: [p], groupe: false, part: 1 }))
  if (m >= 2) cartons.push({ pays: speciaux, groupe: true, part: Math.max(GROUPE_MIN, Math.min(GROUPE_MAX, m, M - cartons.length)) })
  const total = cartons.reduce((n, c) => n + c.part, 0), temps = M * 4
  let fait = 0
  for (const c of cartons) { c.debut = Math.round((fait * temps) / total); fait += c.part; c.temps = Math.round((fait * temps) / total) - c.debut; delete c.part }
  return { cartons }
}

/** Le déroulé : temps (ms) de chaque carton du défilé et des repères qui suivent. */
export function deroule(pays, decalage = 0, reperes = undefined) {
  if (reperes !== undefined) appliquerReperes(reperes)
  const plan = planDefile(pays)
  const apres = (t) => t + decalage
  return {
    ...plan,
    duree: HYMNE.duree,
    decalage,
    coups: HYMNE.coups.map((t) => t + decalage),
    titre: HYMNE.titre + decalage,
    impact: HYMNE.impact + decalage,
    montee: HYMNE.montee + decalage,
    competition: HYMNE.competition + decalage,
    drop: HYMNE.drop + decalage,
    cartonsA: plan.cartons.map((c) => HYMNE.drop + decalage + (c.debut * MESURE) / 4),
    finDefile: apres(HYMNE.finDefile),
    invites: Object.fromEntries(Object.entries(HYMNE.invites).map(([k, v]) => [k, apres(v)])),
    noir: apres(HYMNE.noir), accord: apres(HYMNE.accord), sting: apres(HYMNE.sting),
    fin: HYMNE.duree,
    // repères du film et de la télécommande (s) : invités, tous ensemble, le 12
    reperes: { zooms: apres(HYMNE.invites.titre) / 1000, convergence: apres(HYMNE.invites.ensemble) / 1000,
               plongee: apres(HYMNE.noir) / 1000 },
  }
}

/** 1.28.3 : le début (ms) du carton de chaque invité, toujours sur un temps de la musique (48 temps de 62,06 à
 * 82,29 s, partagés le plus également possible). */
export function debutsInvites(d, n) {
  const temps = (d.invites.finCartes - d.invites.cartes) / (HYMNE.mesuresInvites * 4)
  const tous = HYMNE.mesuresInvites * 4
  return Array.from({ length: Math.max(1, n) }, (_, i) => d.invites.cartes + Math.round((i * tous) / Math.max(1, n)) * temps)
}

/** Le carton du défilé au temps t (index), ou -1 hors défilé. */
export function cartonA(d, t) {
  if (t < d.drop || t >= d.finDefile) return -1
  let i = d.cartonsA.length - 1
  while (i > 0 && t < d.cartonsA[i]) i--
  return i
}

/** La partie de l'hymne au temps t : ouverture, defile, invites, ensemble, final. */
export function partieA(d, t) {
  if (t < d.drop) return 'ouverture'
  if (t < d.finDefile) return 'defile'
  if (t < d.invites.ensemble) return 'invites'
  if (t < d.noir) return 'ensemble'
  return 'final'
}
