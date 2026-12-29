// De la soirée aux scènes : les pays par leur rang (un nombre), leurs points, l'ordre où ils sont appelés. Sans soirée lue : des listes vides.
import { NOMS } from '../pays.js'
/** Les moments, par leur numéro de scène. */
export const M = { arrivee: 0, soir: 1, defile: 2, invites: 3, douze: 4, stop: 5, jury: 6, public: 7, rebours: 8, remontee: 9, vainqueur: 10, podium: 11, fond: 12,
  // 1.69 : les écrans qu'un décor dessiné à plat joue aussi ; un décor en volume ne les a pas et garde l'écran habituel
  preparation: 13, accueil: 14, mode: 15, depart: 16, emission: 17, notre: 18, debout: 19, jumeaux: 20 }
const VIDE = { pays: [], ordreJury: [], classement: [], dernier: 0, devant: [], appels: [], gagne: false, gens: [], hote: -1, titre: [], mot: 'FINALE', avecJury: true }
const lignePays = (c, k) => ({ id: c.id, code: c.code, nom: c.nom || c.pays || NOMS[c.code] || c.code, artiste: c.artiste || '', titre: c.titre || '', rang: k + 1, jury: 0, pub: 0, total: 0, douze: [] })

/** Le dévoilement (`GET …/devoilement`, chansons déjà lues avec leur `code`). `gens` : les invités, dans l'ordre de d.invites. */
export function deDevoilement(d, codeDe) {
  const pays = d.chansons.map((c, k) => lignePays({ ...c, code: codeDe(c), nom: c.pays }, k)), rang = new Map(pays.map((p, i) => [p.id, i])), jures = new Set(d.marche.jures)
  d.invites.forEach((v, q) => v.points.forEach((p) => {
    const i = rang.get(p.chanson)
    if (i === undefined) return
    pays[i][jures.has(v.id) ? 'jury' : 'pub'] += p.points
    if (p.points === 12) pays[i].douze.push(q)
  }))
  for (const p of pays) p.total = p.jury + p.pub
  const publicc = d.marche.public.map((id) => rang.get(id)).filter((i) => i !== undefined), dernier = publicc.at(-1) ?? 0
  const suite = d.classement.map((l) => rang.get(l.chanson)).filter((i) => i !== undefined), classement = [...suite, ...pays.map((_, i) => i).filter((i) => !suite.includes(i))]
  const place = new Map(classement.map((i, k) => [i, k]))
  return { ...VIDE, pays, dernier, classement, appels: publicc.slice(0, -1), avecJury: jures.size > 0,
    ordreJury: pays.map((_, i) => i).sort((a, b) => pays[b].jury - pays[a].jury || a - b),
    devant: pays.map((_, i) => i).filter((i) => i !== dernier && pays[i].total > pays[dernier].jury).sort((a, b) => pays[a].total - pays[b].total || place.get(b) - place.get(a)),
    gagne: classement[0] === dernier, gens: d.invites.map((v) => ({ id: v.id, prenom: v.prenom, jury: jures.has(v.id) })) }
}
/** Le mot des lettres en volume : au plus douze signes que l'on sait dessiner. */
export const motDe = (titres) => { const m = (titres.filter(Boolean).at(-1) || 'FINALE').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase().replace(/[^A-Z0-9 -]/g, '').trim(); return m && m.length <= 14 ? m : 'CE SOIR' }
/** 1.59.1 (demande du propriétaire du 28/12/2026) : le défilé, voiture par voiture ; les Big 5 et le pays hôte montent ensemble, à trois au
 * plus par voiture (ou par bateau) : une ou deux pour tous. Rend, par carton, la liste de ses voitures : des rangs de pays. */
export function voituresDe(cartons) {
  let i = 0
  return cartons.map((c) => {
    const ids = c.pays.map(() => i++), n = Math.ceil(ids.length / 3)
    return Array.from({ length: n }, (_, k) => ids.slice(Math.ceil((k * ids.length) / n), Math.ceil(((k + 1) * ids.length) / n)))
  })
}
/** L'heure d'une voiture qui reste `mesures` mesures : elle arrive et repart à son allure, et ralentit entre les deux. Rend 0 à 1. */
export function allure(u, mesures) {
  if (!(mesures > 1)) return u
  const e = u * mesures, a = 0.4, z = 0.3
  return e < a ? e : e > mesures - z ? 1 - (mesures - e) : a + ((e - a) / (mesures - a - z)) * (1 - a - z)
}
/** L'ouverture (`GET …/ouverture`) : le défilé dans l'ordre des cartons, le pays hôte, les invités. */
export function deOuverture(donnees, cartons) {
  const tous = cartons.flatMap((c) => c.pays), pays = tous.map((p, k) => lignePays(p, k)), h = [...(donnees.pays ?? []).filter((p) => p.statut === 'hote'), donnees.hote].find(Boolean)
  let hote = h ? pays.findIndex((p) => p.code === h.code) : -1
  if (h && hote < 0) hote = pays.push(lignePays(h, pays.length)) - 1
  const titre = (donnees.titre_lignes ?? []).filter(Boolean), lignes = titre.length > 1 ? titre : [donnees.nom || '']
  return { ...VIDE, pays, defile: voituresDe(cartons).flat(), hote, classement: pays.map((_, i) => i), titre: lignes, mot: titre.length > 1 ? motDe(titre) : 'FINALE',
    gens: (donnees.invites ?? []).map((v) => ({ id: v.id, prenom: v.prenom || '', jury: v.jury })) }
}
/** Les invités qui arrivent (le sachet) ; sans personne : les écrans d'attente. */
export const deArrivee = (cartes = []) => ({ ...VIDE, gens: cartes.map((c) => ({ id: c.id, prenom: c.prenom || '', jury: c.jury })) })
