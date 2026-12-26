// Appels à l'API de la régie. Une réponse 401 renvoie à l'écran de connexion.
export class ErreurApi extends Error {
  constructor(message, statut, champ = null) {
    super(message)
    this.statut = statut
    this.champ = champ
  }
}

// 1.20 : l'aperçu de la télécommande est strictement passif (Ultron, constat 1) : toute écriture est refusée ici,
// avant le réseau, quel que soit l'écran qui la tente (fin automatique, toucher, « je regarde »…).
let lectureSeule = false
export function passerEnLectureSeule() { lectureSeule = true }

// 1.53 : pendant « Voir animé » (lib/visite.js), la soirée inventée répond à la place du serveur, images comprises
let visite = null
export function visiter(v) { visite = v }
export const image = (chemin) => (visite ? visite.image(chemin) : chemin)

async function appel(methode, chemin, corps) {
  if (lectureSeule && methode !== 'GET') throw new ErreurApi('Aperçu : lecture seule.', 0)
  const invente = visite?.lire(chemin)
  if (invente !== undefined) return invente
  const r = await fetch(chemin, {
    method: methode,
    headers: corps ? { 'Content-Type': 'application/json' } : undefined,
    body: corps ? JSON.stringify(corps) : undefined,
    credentials: 'same-origin',
  })
  let donnees = null
  try { donnees = await r.json() } catch { /* réponse sans contenu */ }
  if (!r.ok) throw new ErreurApi(donnees?.detail || `Le serveur a répondu ${r.status}.`, r.status, donnees?.champ ?? null)
  return donnees
}

export const api = {
  get: (chemin) => appel('GET', chemin),
  post: (chemin, corps) => appel('POST', chemin, corps ?? {}),
  put: (chemin, corps) => appel('PUT', chemin, corps ?? {}),
  del: (chemin) => appel('DELETE', chemin),          // 1.18 : retirer une chanson
}
