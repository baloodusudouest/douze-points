// 1.75 (demande du propriétaire du 31/12/2026 : « avoir une démo de la notation classement ») : la vraie page des invités (invite/Invite.svelte),
// avec une soirée inventée tenue en mémoire. On note, on range, on envoie pour de vrai à l'écran ; rien ne part au serveur, tout s'oublie en
// changeant d'étape. Les règles (ordre d'après les notes, petit plus, classement à la main, envoi rouvert) sont celles de app/main.py.
import { portrait } from './visite.js'

export const JETON = 'demo'
export const ETAPES = [
  { cle: 'qui', nom: 'Choisir son prénom' },
  { cle: 'noter', nom: 'Noter une chanson' },
  { cle: 'paroles', nom: 'Paroles et traduction' },
  { cle: 'classement', nom: 'Mon classement' },
  { cle: 'envoye', nom: 'Classement envoyé' },
  { cle: 'jumeaux', nom: 'Après le dévoilement' },
]
const MOI = 10, OUVERTE = 9          // l'invitée de la démo ; la chanson ouverte à « Noter »
const MOTS = { 1: 'La mise en scène !', 3: 'Quelle voix.', 5: 'Je danse déjà.', 7: 'Le refrain me reste en tête.', 12: 'Trop de fumée.', 18: 'Frissons au pont.' }
const PLUS = { 3: ['voix'], 7: ['melodie'] }
// un texte écrit pour l'appli, qui n'est celui d'aucune chanson
const TEXTE = [
  { lignes: true, vo: ['Dodici stelle sopra il mare', 'accendo la luce e sto a guardare', 'se canti piano, ti sento già'], fr: ['Douze étoiles au-dessus de la mer', "j'allume la lumière et je regarde", 'si tu chantes doucement, je t\'entends déjà'] },
  { lignes: true, vo: ['Resta, resta fino a domani', 'la notte ci tiene per le mani'], fr: ["Reste, reste jusqu'à demain", 'la nuit nous tient par la main'] },
]
const CONNUS = { 'etat': 'GET', 'prenom': 'POST', 'arrivee': 'PUT', 'note': 'PUT', 'envie': 'PUT', 'classement': 'PUT', 'envoyer': 'POST', 'modifier': 'POST' }

/** La soirée de la démo : `donnees` (GET /api/visite), `etape` (ETAPES). `repondre(methode, suite, corps)` rend { statut, corps }. */
export function creerSoiree(donnees, etape = 'qui') {
  const { soiree } = donnees, chansons = soiree.chansons.map((c) => ({ id: c.id, ordre: c.ordre, pays: c.pays, code_pays: c.code_pays, artiste: c.artiste, titre: c.titre, hors_points: !!c.hors_points, ecoute: {} }))
  const combien = { qui: 0, noter: OUVERTE - 1, paroles: OUVERTE - 1 }[etape] ?? chansons.length
  let moi = null, main = null          // main : l'ordre rangé à la main, ou null
  const entrer = (id) => { const g = soiree.participants.find((x) => x.id === id); moi = { id, prenom: g.prenom, etat: 'en_cours', notes: {}, envies: [], chanson_ajoutee: false, carte: false } }
  if (etape !== 'qui') {
    entrer(MOI)
    moi.carte = true
    for (const c of chansons.slice(0, combien)) moi.notes[c.id] = { valeur: 7 + ((c.id * 37) % 48) / 4, commentaire: MOTS[c.id] ?? '', plus: PLUS[c.id] ?? null }
    if (etape === 'envoye' || etape === 'jumeaux') moi.etat = 'envoye'
  }
  const rang = Object.fromEntries(chansons.map((c) => [c.id, c.ordre]))
  const avant = (a, b) => moi.notes[b].valeur - moi.notes[a].valeur || !!moi.notes[b].plus - !!moi.notes[a].plus || rang[a] - rang[b]
  function ordre() {
    const ids = Object.keys(moi.notes).map(Number).sort(avant)
    if (!main) return ids
    const range = main.filter((x) => moi.notes[x])
    for (const x of ids) if (!range.includes(x)) { const i = range.findIndex((y) => avant(x, y) < 0); range.splice(i < 0 ? range.length : i, 0, x) }
    return (main = range)
  }
  const copie = () => moi && structuredClone({ ...moi, classement: ordre(), classement_main: !!main })
  const etat = () => ({ nom: soiree.nom, concours: soiree.concours, annee: soiree.annee, emission: soiree.emission, etat: etape === 'jumeaux' ? 'devoilee' : 'ouverte', ecran_note: donnees.ecran_note ?? 'fusion', pas_note: 0.25, bareme: [12, 10, 8, 7, 6, 5, 4, 3, 2, 1],
    images: soiree.images, douze: soiree.douze, decor: !!donnees.decor, chansons, chanson_en_cours: combien < chansons.length ? OUVERTE : null, moi: copie(),
    invites: soiree.participants.map((g, k) => ({ id: g.id, prenom: g.prenom, jury: g.jury, pris: g.id === moi?.id || (g.id !== MOI && k % 3 !== 1), envoye: g.id === moi?.id ? moi.etat === 'envoye' : etape === 'envoye' && k % 4 !== 1 })),
    photos: { actives: etape === 'jumeaux', soiree: 0, miennes: 0, plafond: 0 } })
  // 1.77 : après le dévoilement : le jumeau de l'invitée, le podium, le classement
  function resultats() {
    const duo = donnees.jumeaux.duos.find((d) => d.invites.some((x) => x.id === MOI)) ?? { cle: 'demo', invites: [{ id: MOI, prenom: 'Zoé' }, { id: 1, prenom: 'Aglaé' }], reciproques: true, tranche: 'Frères ou sœurs', photos: 0, photo: null }
    return structuredClone({ ...donnees.devoilement, vrais: [], comparaison: null, affinites: null, jumeaux: { miens: [duo], a_jumeau: true } })
  }
  const refus = (statut, detail) => ({ statut, corps: { detail } }), ok = (corps) => ({ statut: 200, corps })

  function repondre(methode, suite, corps = {}) {
    if (suite.startsWith('paroles/')) return ok({ texte: TEXTE, francais: 'ia', langues: ['italien'], ecoute: {},
      infos: { auteurs: ['Auteur Inventé', 'Compositrice Inventée'] }, pays: { participations: 40, victoires: [1987], meilleur: 1, meilleur_annee: 1987 } })
    if (methode === 'GET' && suite === 'decor' && donnees.decor) return ok(structuredClone(donnees.decor))          // 1.84.2
    if (etape === 'jumeaux' && methode === 'GET' && suite === 'resultats') return ok(resultats())
    if (etape === 'jumeaux' && methode === 'GET' && suite === 'notes') return ok(donnees.devoilement.invites.map((g) => ({ id: g.id, prenom: g.prenom, jury: g.jury,
      notes: g.points.map((p) => ({ chanson: p.chanson, note: p.note, points: p.points, commentaire: (p.chanson + g.id) % 3 ? '' : MOTS[[1, 3, 5, 7, 12, 18][(p.chanson + g.id) % 6]], plus: null })).sort((a, b) => b.note - a.note) })))
    if (CONNUS[suite] !== methode) return refus(404, 'Pas dans la démo.')
    if (suite === 'etat') return ok(etat())
    if (suite === 'prenom') { entrer(corps.participation_id); main = null; return ok({ jeton_telephone: JETON }) }
    if (!moi) return refus(403, 'Choisis ton prénom.')
    if (suite === 'arrivee') { moi.carte = true; return ok({ ok: true }) }
    if (suite === 'envoyer') { if (!Object.keys(moi.notes).length) return refus(409, "Note au moins une chanson avant d'envoyer."); moi.etat = 'envoye'; return ok({ ok: true }) }
    if (suite === 'envie') { moi.envies = [...moi.envies.filter((x) => x !== corps.chanson_id), ...(corps.voulue ? [corps.chanson_id] : [])]; return ok({ envies: [...moi.envies] }) }
    if (suite === 'note') {
      if (corps.valeur === null || corps.valeur === undefined) delete moi.notes[corps.chanson_id]
      else {
        const n = moi.notes[corps.chanson_id]
        if (main && n && donnees.ecran_note === 'fusion' && (n.valeur !== corps.valeur || !!n.plus !== !!corps.plus)) main = main.filter((x) => x !== corps.chanson_id)          // 1.83 : renotée, elle seule change de place
        moi.notes[corps.chanson_id] = { valeur: corps.valeur, commentaire: String(corps.commentaire ?? '').trim().slice(0, 280), plus: corps.plus ?? null }
      }
    }
    if (suite === 'classement') main = corps.auto ? null : [...corps.ordre]
    moi.etat = 'en_cours'          // y toucher rouvre un classement envoyé
    return ok(suite === 'modifier' ? { ok: true } : { moi: copie() })
  }
  // où la page s'ouvre
  const depart = { noter: { chanson: OUVERTE }, paroles: { chanson: OUVERTE, volet: 'paroles' }, classement: { onglet: 'classement' }, envoye: { onglet: 'classement' } }[etape] ?? {}
  return { repondre, depart, image: (chemin) => { const m = chemin?.match(/\/portrait\/(\d+)$/); return m ? portrait(+m[1]) : chemin } }
}
