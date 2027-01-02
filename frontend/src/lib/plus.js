// 1.72 (demande du propriétaire du 31/12/2026) : le « petit plus » d'une chanson, pour départager deux pays à la même note, et pourquoi.
// Mêmes clés que PLUS (app/main.py).
export const RAISONS = { voix: 'Voix', langue: 'Langue', scenique: 'Tableau', melodie: 'Mélodie', costumes: 'Costumes', artiste: 'Artiste', emotion: 'Émotion' }
export const direPlus = (plus) => (plus ? Object.keys(RAISONS).filter((r) => plus.includes(r)).map((r) => RAISONS[r]).join(', ') || 'Petit plus' : '')
export const SERVICES = { youtube: 'YouTube', spotify: 'Spotify', apple: 'Apple Music' }

/** La liste d'un invité en texte, à coller dans une conversation : une chanson par paragraphe, avec un lien. */
export function texteEnvies(nom, chansons) {
  return [`Mes chansons, ${nom}`, ...chansons.map((c) => {
    const e = c.ecoute ?? {}, lien = Object.values(e).find((x) => x.sur) ?? e.youtube
    return `${c.pays} : ${[c.artiste, c.titre].filter(Boolean).join(', ')}${lien ? `\n${lien.lien}` : ''}`
  })].join('\n\n')
}
