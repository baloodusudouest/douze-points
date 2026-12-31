// 1.21 : la vidéo du générique de l'ouverture « tout le monde est là » (Réglages › Vidéos).
//
// Ultron (constat 3) : le générique part longtemps après le dernier clic, et Safari sur iPhone refuse de lire une vidéo
// avec le son sans geste. On « amorce » donc un seul élément vidéo pendant un geste (clic « Démarrer la soirée »,
// « Allumer l'écran télé ») : lu en muet puis arrêté, il garde ensuite le droit de jouer avec le son. L'ouverture
// reprend ce même élément ; si la lecture avec le son échoue quand même, elle passe en muet et propose « Toucher pour
// le son ».

let element = null

// 1.72 (demande du propriétaire du 31/12/2026 : cinq à dix secondes entre la chanson et le générique) : ce qui va se jouer est lu en
// entier pendant le mode d'emploi. adresse → { url (null : pas encore là), arret }
const avance = new Map()
let adresseLue = ''

/** Les vidéos à lire d'avance pour ces données d'ouverture, dans l'ordre où elles se jouent. */
export function aLire(donnees) {
  const film = donnees?.film?.a_jour && donnees.soiree_id > 0 ? donnees.film : null, g = donnees?.generique
  if (film?.entier && g?.present) return [adresseDuFilm(donnees, film.entier.version, true)]
  return [...(g?.present ? [adresseDuGenerique(g)] : []), ...(film ? [adresseDuFilm(donnees, film.version, false)] : [])]
}
export const adresseDuGenerique = (g) => `/api/videos/${g?.nom || 'generique'}?v=${g?.version || 0}`
export const adresseDuFilm = (donnees, version, entier) => `/api/soirees/${donnees.soiree_id}/ouverture/film?${entier ? 'entier=true&' : ''}v=${version}`

/** Garde ces vidéos-là prêtes, et elles seules. */
export async function davance(adresses) {
  for (const [a, x] of avance) {
    if (adresses.includes(a)) continue
    avance.delete(a)
    x.arret.abort()
    if (x.url) { URL.revokeObjectURL(x.url); if (adresseLue === a) adresseLue = '' }
  }
  for (const a of adresses) {
    if (avance.has(a)) continue
    const ici = { url: null, arret: new AbortController() }
    avance.set(a, ici)
    try {
      const r = await fetch(a, { credentials: 'same-origin', signal: ici.arret.signal })
      if (!r.ok) throw new Error(String(r.status))
      const b = await r.blob()
      if (avance.get(a) === ici) ici.url = URL.createObjectURL(b)
    } catch { if (avance.get(a) === ici) avance.delete(a) /* lue en direct du NAS */ }
  }
}

function creer() {
  if (element || typeof document === 'undefined') return element
  element = document.createElement('video')
  element.playsInline = true
  element.setAttribute('playsinline', '')
  element.preload = 'metadata'
  element.className = 'generique-video'
  return element
}

/** À appeler dans un geste de l'utilisateur. Sans vidéo déposée (404), rien ne se passe. */
export function amorcer() {
  const v = creer()
  if (!v) return
  try {
    if (!v.src) v.src = `/api/videos/generique?amorce=${Date.now()}`
    v.muted = true
    const p = v.play()
    if (p && p.then) p.then(() => { v.pause(); v.currentTime = 0 }).catch(() => {})
  } catch { /* pas de vidéo : rien */ }
}

/** L'élément vidéo amorcé, prêt à lire cette adresse (le générique, ou le film de l'ouverture) ; déjà lue d'avance : elle part aussitôt. */
export function prendre(adresse) {
  const v = creer()
  if (adresseLue !== adresse || !v.src) { adresseLue = adresse; v.src = avance.get(adresse)?.url ?? adresse }
  v.currentTime = 0
  return v
}

/** Lecture avec le son si possible ; sinon en muet. Rend vrai si le son passe. */
export async function lire(v, { muet = false } = {}) {
  v.muted = muet
  try { await v.play(); return !muet } catch { /* son refusé */ }
  v.muted = true
  try { await v.play() } catch { /* même muette : l'appelant passe à la suite sur « error » */ }
  return false
}

/** 1.22 : l'élément tel qu'il est (sans le remettre au début) : « Toucher pour le son » ne relance pas la vidéo. */
export function courant() { return element }

export function arreter() {
  if (!element) return
  try { element.pause() } catch { /* rien */ }
  element.remove()
}
