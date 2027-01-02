// 1.53 (demande du propriétaire du 26/12/2026) : « Voir animé » joue tous les écrans de la télé, avec une soirée inventée.
//
// Ce sont les vrais écrans (pages/Tele.svelte et la suite), dans un cadre : la page « #/tele?visite=1 » (pages/Visite.svelte), muette
// et en lecture seule. Ils demandent leurs données au serveur comme d'habitude ; pendant la visite, lib/api.js les prend ici. La soirée
// inventée vient de GET /api/visite (app/visite.py) ; ici, seulement l'ordre des écrans, leurs temps et ce que chacun lit.
// Le cadre et la régie se parlent par messages (même adresse seulement) : lib/VisiteHabillage.svelte.

import { appliquerReperes, HYMNE } from './hymne.js'
import { courbe } from './sachet.js'
import { FILMS } from './filmInvite.js'

/** Les écrans, dans l'ordre de la soirée. `s` : secondes ; `de` : où en est le dévoilement (ms de sa musique) ; `saut` : où entrer
 * quand on y va directement (les derniers pays du public sont montrés, les premiers n'ont souvent aucun point ; la remontée ne se joue que si on arrive pendant le compte à rebours). */
export const SCENES = [
  { cle: 'controle', nom: 'Essai du salon', s: 4, ecran: 'controle' },
  { cle: 'preparation', nom: 'La soirée se prépare', s: 5, ecran: 'preparation', phase: 'preparation' },
  { cle: 'accueil', nom: 'Accueil et QR code', s: 6, ecran: 'accueil', phase: 'accueil', arrives: 0 },
  { cle: 'arrivee', nom: 'Une arrivée et sa carte', s: 17, ecran: 'accueil', phase: 'accueil', arrives: 1 },
  { cle: 'arrivees', nom: 'Plusieurs arrivées, plusieurs cartes', s: 17, ecran: 'accueil', phase: 'accueil', arrives: Infinity },
  { cle: 'mode-emploi', nom: "Mode d'emploi", s: 9, ecran: 'accueil', phase: 'mode_emploi', arrives: Infinity },
  { cle: 'depart', nom: 'Tout le monde est là', s: 8, ecran: 'accueil', phase: 'depart', arrives: Infinity },
  ...[['titre', "L'hymne : ce soir", 14], ['defile', "L'hymne : le défilé des pays", 9], ['groupe', "L'hymne : les grands pays", 3.6],
    ['invites', "L'hymne : les invités", 20], ['ensemble', "L'hymne : tous ensemble", 7], ['douze', "L'hymne : le 12", 6]]
    .map(([vers, nom, s]) => ({ cle: `hymne-${vers}`, nom, s, ecran: 'accueil', phase: 'ouverture', arrives: Infinity, vers })),
  { cle: 'emission', nom: "Place à l'émission", s: 5, ecran: 'emission', phase: 'bascule' },
  { cle: 'attente', nom: 'On veut les notes !', s: 7, ecran: 'preparation', phase: 'preparation_devoilement' },
  { cle: 'stop', nom: 'Fin des votes', s: 9, ecran: 'devoilement', de: 0 },
  { cle: 'jury', nom: 'Les points du jury', s: 8, ecran: 'devoilement', de: 9000 },
  { cle: 'public', nom: 'Les points du public', s: 15, ecran: 'devoilement', de: 59000 },
  { cle: 'compte', nom: 'Compte à rebours', s: 6, ecran: 'devoilement', de: 89000 },
  { cle: 'remontee', nom: 'La remontée du dernier pays', s: 15, ecran: 'devoilement', de: 95000, saut: 94300 },
  { cle: 'vainqueur', nom: 'Le vainqueur', s: 4.5, ecran: 'devoilement', de: 110000 },
  { cle: 'podium', nom: 'Le podium', s: 12, ecran: 'devoilement', de: 114500 },
  { cle: 'notre-pays', nom: 'Et notre pays ?', s: 8, ecran: 'devoilement', de: 126500 },
  { cle: 'debout', nom: 'Tout le monde debout !', s: 10.5, ecran: 'jumeaux', debout: 10 },
  { cle: 'jumeaux', nom: 'Les jumeaux de vote', s: 16, ecran: 'jumeaux', debout: 0 },
]

/** 1.75 : où en est la vraie musique du dévoilement quand la visite, plus courte, en est à `ms`. Chaque moment part de son vrai repère ; la
 * remontée se cale sur sa fin, pour que la victoire tombe juste. */
export function musiqueA(ms, courts, vrais) {
  const cles = ['jury', 'public', 'revelation', 'remontee', 'victoire', 'podium', 'fin']
  let de = 0, vrai = 0
  for (const c of cles) {
    if (ms < courts[c]) return c === 'victoire' ? Math.max(vrai, vrais[c] - (courts[c] - ms)) : vrai + ms - de
    de = courts[c]; vrai = vrais[c]
  }
  return vrai + ms - de
}

/** 1.75 : le programme de « Montrer l'application » : les mêmes écrans, avec les vidéos déposées à leur place. `n` : l'écran de la visite ;
 * `video` : { nom, version }, jouée par la page elle-même. */
export function programme(videos = {}, scenes = SCENES) {
  const sortie = []
  scenes.forEach(({ cle, nom }, n) => {
    if (cle === 'attente' && videos.avant) sortie.push({ cle, nom: 'Avant le dévoilement', video: videos.avant })
    else if (cle === 'mode-emploi' && videos.mode_emploi) sortie.push({ cle, nom: "Mode d'emploi en chanson", video: videos.mode_emploi })
    else sortie.push({ cle, nom, n })
    if (cle === (scenes === SCENES ? 'depart' : 'mode-emploi') && videos.generique) sortie.push({ cle: 'generique', nom: 'Le générique', video: videos.generique })
  })
  return sortie
}

/** 1.75 : « Essayer cette émission » : un court extrait de chaque moment qui a son fichier. `s` : le temps de l'extrait. */
const EXTRAITS = { accueil: 7, arrivee: 13, 'mode-emploi': 8, generique: 8, 'hymne-titre': 7, 'hymne-defile': 7, attente: 9, stop: 8, vainqueur: 4.4, podium: 7 }
/** 1.77 : « Essayer sur cet appareil » : chaque moment de l'émission jusqu'au bout de sa musique, ou de sa section pour l'hymne et le dévoilement.
 * `son` : celui de GET /api/visite?entier=true. Les écrans sont ceux de SCENES, avec d'autres temps ; la même liste sert à la page et à son cadre. */
export function scenesEntieres(son) {
  const scene = (cle, plus) => ({ ...SCENES.find((x) => x.cle === cle), ...plus }), r = son.reperes, s = (a, b) => Math.max(1, (b - a) / 1000)
  appliquerReperes(son.hymne?.reperes ?? null)
  const h = HYMNE, d = son.hymne?.decalage_ms ?? 0, fin = Math.max(h.sting + 2000, (son.durees?.hymne ?? 0) * 1000)
  // le groupe des grands pays est dans le défilé : la section va jusqu'au bout
  const hymne = [['titre', 0, h.drop + d], ['defile', h.drop, h.finDefile], ['invites', h.invites.titre, h.invites.ensemble], ['ensemble', h.invites.ensemble, h.noir], ['douze', h.noir, fin - d]]
  return [
    scene('accueil', { s: son.durees?.attente || 12 }),
    scene('arrivee', { s: courbe(son.sachet).fin / 1000 + 3 }),
    scene('mode-emploi'),
    ...(son.hymne?.present ? hymne.map(([cle, a, b]) => scene(`hymne-${cle}`, { s: s(a, b), ...(cle === 'titre' ? { vers: 'debut' } : {}) })) : []),
    scene('attente', { s: son.durees?.chant || 13 }),
    scene('stop', { s: s(0, r.jury) }), scene('jury', { de: r.jury, s: s(r.jury, r.public) }), scene('public', { de: r.public, s: s(r.public, r.revelation) }),
    scene('compte', { de: r.revelation, s: 6 }), scene('remontee', { de: r.revelation + 6000, saut: r.revelation + 5300, s: s(r.revelation + 6000, r.victoire) }),
    scene('vainqueur', { de: r.victoire, s: s(r.victoire, r.podium) }), scene('podium', { de: r.podium, s: s(r.podium, r.fin) }), scene('notre-pays', { de: r.fin }),
    scene('jumeaux'),
  ]
}
export const entier = (son) => [...programme(son.videos, scenesEntieres(son)), ...FILMS.map((f) => ({ cle: `invite-${f.cle}`, nom: f.nom, film: f }))]

export const extraits = (videos) => programme(videos).filter((x) => EXTRAITS[x.cle]).map((x) => ({ ...x, s: EXTRAITS[x.cle] }))

const PREMIERE_ARRIVEE = 800                 // ms : l'écran lit d'abord la salle d'avant, sinon l'arrivée passe pour « déjà là »

const svg = (corps, l = 100, h = 100) => `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${l} ${h}" width="${l * 6}" height="${h * 6}">${corps}</svg>`)}`
const PEAUX = ['#f1c7a5', '#c98f66', '#8d5a3b', '#e3ac84', '#6d4330'], CHEVEUX = ['#2b1d18', '#7a4a24', '#d9a441', '#a33a22', '#4c4650'], FONDS = [['#ff8a5c', '#8c2f66'], ['#4fb3a5', '#1c4668'], ['#f2c14e', '#b3502b'], ['#7d8fe0', '#392a6b'], ['#e0709c', '#5c2350']]
const buste = (k, x = 0) => `<g transform="translate(${x} 0)"><path d="M14 100C16 78 32 72 50 72S84 78 86 100Z" fill="${FONDS[(k + 2) % 5][0]}"/><rect x="42" y="58" width="16" height="20" rx="7" fill="${PEAUX[k % 5]}"/>
  ${k % 2 ? `<path d="M27 74C22 40 30 18 50 18S78 40 73 74Z" fill="${CHEVEUX[k % 5]}"/>` : ''}<ellipse cx="50" cy="45" rx="17" ry="21" fill="${PEAUX[k % 5]}"/><path d="M32 42C31 24 40 19 50 19S69 24 68 42C62 34 56 31 47 31S36 35 32 42Z" fill="${CHEVEUX[k % 5]}"/>
  <circle cx="43.5" cy="46" r="1.9" fill="#231a17"/><circle cx="56.5" cy="46" r="1.9" fill="#231a17"/><path d="M42 54Q50 61 58 54" fill="none" stroke="#7a2f2a" stroke-width="2" stroke-linecap="round"/></g>`
const fond = (k, l = 100) => `<defs><linearGradient id="f" x2="1" y2="1"><stop stop-color="${FONDS[k % 5][0]}"/><stop offset="1" stop-color="${FONDS[k % 5][1]}"/></linearGradient></defs><rect width="${l}" height="100" fill="url(#f)"/>`
/** Le portrait d'un invité inventé (dessiné, personne de réel) ; le selfie d'un duo. */
export const portrait = (k) => svg(fond(k) + buste(k))
export const selfie = (a, b) => svg(fond(a + 1, 150) + buste(a, 2) + buste(b, 48), 150)
/** Quatre photos dessinées, pour un invité dont aucune vraie photo ne vient ; et la photo de l'apéro. */
const dessinees = (k) => [selfie(k, k + 1), svg(fond(k + 2, 75) + buste(k, -12), 75), svg(fond(k + 3, 150) + buste(k, 25), 150), selfie(k + 3, k)]
const apero = () => svg(fond(2, 150) + buste(4, -14) + buste(1, 64) + buste(0, 24) + buste(3, 44) + buste(2, 4), 150)
/** Un carré qui a l'air d'un QR code et n'en est pas un : rien à scanner pendant la visite. */
export function fauxQr() {
  let d = '', g = 7
  const coin = (x, y) => x < 8 && y < 8 || x > 16 && y < 8 || x < 8 && y > 16
  for (let y = 0; y < 25; y++) for (let x = 0; x < 25; x++) { g = (g * 1103515245 + 12345) % 2147483648; if (!coin(x, y) && g / 2147483648 > 0.52) d += `M${x + 3} ${y + 3}h1v1h-1z` }
  const oeil = (x, y) => `<path d="M${x} ${y}h7v7h-7z" fill="#151311"/><path d="M${x + 1} ${y + 1}h5v5h-5z" fill="#f2ece2"/><path d="M${x + 2} ${y + 2}h3v3h-3z" fill="#151311"/>`
  return svg(`<rect width="31" height="31" fill="#f2ece2"/><path d="${d}" fill="#151311"/>${oeil(3, 3)}${oeil(21, 3)}${oeil(3, 21)}`, 31, 31)
}

/** La visite : `donnees` (GET /api/visite), `habillage` ({ id, donnees } ou null), `maintenant` (ms, remplacé dans les tests).
 * `cartes` : la promesse des vraies photos du tag ({ cartes }, GET /api/visite/cartes).
 * `lire(chemin)` rend ce que le serveur aurait répondu, ou undefined : cette adresse n'est pas de la visite. */
export function creerVisite(donnees, habillage = null, maintenant = () => performance.now(), cartes = Promise.resolve({ cartes: {} }), scenes = SCENES) {
  const { soiree, devoilement, jumeaux, ouverture } = donnees, racine = `/api/soirees/${soiree.id}`, debuts = devoilement.bords.debuts
  const porte = habillage?.donnees ? { ...habillage, pays: ouverture.pays.map((p) => p.code) } : null
  let tenu = false                             // 1.75 : « Rester sur cet écran » : il ne passe pas au suivant, `fini` dit qu'il est au bout
  let n = 0, depuis = maintenant(), avance = 0, attendu = false          // attendu : le temps part à la première lecture du dévoilement
  function etat() {
    let t = maintenant() - depuis
    if (tenu && t >= scenes[n].s * 1000) return { n, scene: scenes[n], t: scenes[n].s * 1000 - 1 + avance, fini: true }
    while (n < scenes.length - 1 && t >= scenes[n].s * 1000) { t -= scenes[n].s * 1000; depuis = maintenant() - t; n++; avance = 0 }
    return { n, scene: scenes[n], t: t + avance }
  }
  function aller(k) {
    n = Math.max(0, Math.min(scenes.length - 1, k)); depuis = maintenant()
    attendu = !!scenes[n].saut; avance = attendu ? scenes[n].saut - scenes[n].de : 0
  }
  const arrives = () => {
    const { n: k, scene, t } = etat(), avant = scenes[k - 1]?.arrives ?? 0
    return scene.arrives > avant && t < PREMIERE_ARRIVEE ? avant : scene.arrives ?? 0
  }
  function tele() {
    const { scene, t } = etat(), reste = Math.max(0, scene.s * 1000 - t)
    return { soiree_id: soiree.id, ecran: scene.ecran, version: 1, ecoule_ms: t, connecte: true, habillage: porte, douze: soiree.douze, debout: scene.debout ?? 0,
      controle: scene.ecran === 'controle' ? { etape: 'image' } : null,
      ouverture: { version: 1, etape: scene.vers ? 'carte' : 'fini', saut: 0, geste: '', vers: scene.vers ?? '' },
      deroule: { phase: scene.phase ?? 'devoilement', reste_ms: reste, appli: 'Plex' } }
  }
  function devoile() {
    if (attendu) { attendu = false; depuis = maintenant() }
    const { scene, t } = etat(), ms = (scene.de ?? 0) + t, fin = devoilement.marche.fin
    let pas = 0
    while (pas < fin && ms >= debuts[pas + 1] * 1000) pas++
    const debut = debuts[pas] * 1000, suite = Math.min(debuts[pas + 1] * 1000, (scene.de ?? 0) + scene.s * 1000)
    return { ...devoilement, pas, habillage: porte, podium_ms: scene.cle === 'notre-pays' ? 0 : devoilement.podium_ms,
      auto: { actif: true, pause: false, terminer: false, preparation_ms: 0, prochain_dans: Math.max(200, suite - ms), duree: (debuts[pas + 1] - debuts[pas]) * 1000, ecoule_ms: ms - debut, musique_ms: ms,
        ...(donnees.sonore ? { son_ms: musiqueA(ms, devoilement.bords.reperes, donnees.son.reperes) } : {}) } }
  }
  function duos() {
    const { scene, t } = etat(), avec = scene.debout === 0 && t > 3500          // un selfie arrive pendant que l'écran est là
    return { ...jumeaux, duos: jumeaux.duos.map((d, k) => (k === 0 && avec ? { ...d, photos: 1, photo: 1 } : d)) }
  }
  const gens = () => { const a = arrives(); return soiree.participants.map((g, k) => ({ ...g, arrive: k < a })) }
  const lire = (chemin) => {
    const c = chemin.split('?')[0]
    if (c === '/api/tele') return tele()
    if (!c.startsWith(racine)) return undefined
    if (c === `${racine}/ouverture/cartes`) return cartes.then((r) => ({ message: '', cartes: Object.fromEntries(soiree.participants.map((g) => [g.id, r.cartes?.[g.id]?.length ? r.cartes[g.id] : dessinees(g.id)])) }))
    return structuredClone({ '': () => ({ ...soiree, participants: gens() }), '/ouverture': () => ({ ...ouverture, habillage: porte }), '/devoilement': devoile, '/jumeaux': duos }[c.slice(racine.length)]?.() ?? null)
  }
  const image = (chemin) => {
    if (!chemin?.startsWith(racine)) return chemin
    const [, sorte, id] = chemin.slice(racine.length).split('/')
    if (sorte === 'qr.svg') return fauxQr()
    if (sorte === 'photos') return selfie(...jumeaux.duos[0].invites.map((g) => g.id))
    return sorte === 'invites' ? portrait(+id) : null
  }
  for (const g of ouverture.invites) g.portrait = portrait(g.id)
  ouverture.apero = apero()
  return { lire, image, etat, aller, tenir: (oui) => { tenu = oui } }
}
