// 1.61 : les temps des arrivées en grand spectacle, en secondes. Tout l'écran ne dépend que de l'heure donnée (essais, tests).
// R : le visage est net. Un invité de plus : la scène repart pour lui (P secondes), son nom reste au moins deux secondes.
export const REVELE = { coffre: 7.6, coulee: 8.4 }
export const PAR_INVITE = 2.9, PASSAGE = 0.9, TENUE = 2.7, SORTIE = 1.5
export const GENRES = Object.keys(REVELE)

const borne = (x) => Math.min(1, Math.max(0, x))
export const doux = (a, b, x) => { const u = borne((x - a) / (b - a)); return u * u * (3 - 2 * u) }

/** Quand la scène s'efface, et quand tout est fini. */
export const finDe = (genre, n = 1) => REVELE[genre] + (Math.max(1, n) - 1) * PAR_INVITE + TENUE
export const dureeDe = (genre, n = 1) => finDe(genre, n) + SORTIE

/** Qui est à l'image : `k` (rang), `suivant`, `m` (0 à 1 : passage au suivant), `nom` (0 à 1 : son nom est écrit). */
export function quiEst(genre, t, n = 1) {
  const R = REVELE[genre], u = t - R
  if (u < 0) return { k: 0, suivant: 0, m: 0, nom: 0 }
  const k = Math.min(n - 1, Math.floor(u / PAR_INVITE)), dans = u - k * PAR_INVITE
  const m = k < n - 1 ? borne((dans - (PAR_INVITE - PASSAGE)) / PASSAGE) : 0
  return { k, suivant: Math.min(n - 1, k + 1), m, nom: doux(0.05, 0.4, dans) * (1 - doux(0, 0.35, m)) }
}

/** Le genre joué : « alterne » change à chaque arrivée. */
export const genreDe = (reglage, numero = 0) => (reglage === 'alterne' ? GENRES[Math.abs(numero) % GENRES.length] : GENRES.includes(reglage) ? reglage : null)

/** Un nombre stable tiré du prénom : la même entrée pour la même personne, jamais celle d'un autre. */
export function graineDe(prenom = '') { let h = 2166136261; for (const c of prenom) h = Math.imul(h ^ c.codePointAt(0), 16777619); return ((h >>> 0) % 9973) / 9973 }

/** 1.69.1 : l'arrivée jouée dans l'habillage `id` : son choix à lui (Réglages › Un habillage) ; sinon sa mise en scène (« decor ») s'il en a
 * une (`scene`), ou le choix commun d'avant. */
export function arriveeDe(reglages, id = '', scene = false) {
  let par = {}
  try { par = JSON.parse(reglages?.arrivees || '{}') } catch { /* illisible : le départ */ }
  const v = par[id]
  return scene ? v ?? 'decor' : v && v !== 'decor' ? v : reglages?.carte_arrivee || 'photo'
}
