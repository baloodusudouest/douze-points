// 1.83 : la place d'une chanson parmi celles déjà notées, pour l'écran de note (invite/EcranNote.svelte) et sa bande (invite/Bande.svelte).
// Même règle que classement_par_notes (app/points.py) : la note, puis le petit plus, puis l'ordre de passage.
// Une « place » : { id, pays, code, ordre, valeur, plus (booléen), mot, raisons }
/** Négatif : `a` passe devant `b`. */
export const devant = (a, b) => b.valeur - a.valeur || b.plus - a.plus || a.ordre - b.ordre
export const enPlace = (c, n) => ({ id: c.id, pays: c.pays, code: c.code_pays, ordre: c.ordre, valeur: n.valeur, plus: !!n.plus, mot: n.commentaire ?? '', raisons: n.plus ?? null })
/** Les chansons notées, sauf une, de la première à la dernière. */
export const places = (chansons, notes, sauf) => chansons.filter((c) => c.id !== sauf && notes[c.id]).map((c) => enPlace(c, notes[c.id])).sort(devant)
export const ordinal = (n) => (n === 1 ? '1re' : `${n}e`)
const liste = (l) => (l.length > 3 ? `${l.slice(0, 2).join(', ')} et ${l.length - 2} autres` : l.length > 1 ? `${l.slice(0, -1).join(', ')} et ${l.at(-1)}` : l[0])
/** « 3e de ta soirée, à égalité avec Suède et Ukraine. Ton pouce te met devant. » */
export function direPlace(ici, autres) {
  const egales = autres.filter((x) => x.valeur === ici.valeur)
  const debut = `${ordinal(autres.filter((x) => devant(x, ici) < 0).length + 1)} de ta soirée`
  if (!egales.length) return debut + '.'
  const aidee = egales.find((x) => x.plus)
  return `${debut}, à égalité avec ${liste(egales.map((x) => x.pays))}.${ici.plus && !aidee ? ' Ton pouce la met devant.' : !ici.plus && aidee ? ` ${aidee.pays} a un pouce et reste devant.` : ''}`
}
