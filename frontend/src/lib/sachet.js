// 1.76 (demande du propriétaire du 01/01/2027) : l'arrivée d'un invité calée sur sa musique. Les repères sont en millisecondes de la musique ;
// l'animation garde ses propres temps (13 s, lib/Sachet.svelte) et c'est l'horloge qui ralentit ou accélère entre deux repères.
// Autour de la sortie de la carte, du retournement et de la pose, elle va à sa vitesse normale : le geste ne change pas.
// Vérifié par node (sachet.test.mjs). Mêmes écarts que `_reperes_ouverture` (app/main.py).
export const SACHET = { dechire: 3430, sort: 3900, visage: 6500, envol: 10080, pose: 11180 }
const VISUEL = [0, 3430, 3900, 4900, 6300, 6850, 10080, 11180, 13000]

/** `{ fin, pareil, visuel(ms), segments }` : `visuel` donne le temps de l'animation à tel moment de la musique. Des repères faux : ceux de l'appli. */
export function courbe(reperes) {
  const poser = (p) => [0, p.dechire, p.sort, p.sort + 1000, p.visage - 200, p.visage + 350, p.envol, p.pose, p.pose + 1820]
  let m = poser({ ...SACHET, ...reperes })
  if (!m.every((x, i) => Number.isFinite(x) && (!i || x > m[i - 1]))) m = poser(SACHET)
  const segments = m.slice(0, -1).map((a, i) => ({ a, v: VISUEL[i], pente: (VISUEL[i + 1] - VISUEL[i]) / (m[i + 1] - a) }))
  segments.push({ a: m.at(-1), v: VISUEL.at(-1), pente: 1 })          // après la fin : les cartes suivantes d'un même sachet
  return {
    fin: m.at(-1), pose: m[7], envol: m[6], segments, pareil: m.every((x, i) => x === VISUEL[i]),
    visuel(ms) { const s = segments.findLast((x) => ms >= x.a) ?? segments[0]; return s.v + (ms - s.a) * s.pente },
  }
}
