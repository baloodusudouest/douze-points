import assert from 'node:assert/strict'
import { dureeDe, finDe, genreDe, GENRES, graineDe, quiEst, REVELE } from './temps.js'
import { versCarre } from './coulee.js'
for (const g of GENRES) {
  assert.ok(dureeDe(g, 1) >= 8 && dureeDe(g, 1) <= 13, g)
  assert.ok(dureeDe(g, 12) < 58, 'le serveur n\'attend pas plus d\'une minute')
  for (const n of [1, 2, 6, 12]) {
    const lu = Array(n).fill(0)
    for (let t = 0; t < finDe(g, n); t += 0.02) {
      const q = quiEst(g, t, n)
      if (t < REVELE[g]) assert.equal(q.nom, 0)
      if (q.nom > 0.9) lu[q.m < 0.5 ? q.k : q.suivant] += 0.02
    }
    lu.forEach((s, i) => assert.ok(s >= 1.6, `${g} ${n} : le nom ${i} reste ${s.toFixed(1)} s`))
  }
}
assert.equal(genreDe('photo', 3), null); assert.notEqual(genreDe('alterne', 0), genreDe('alterne', 1)); assert.equal(genreDe('coulee', 1), 'coulee')
assert.equal(graineDe('Aglaé'), graineDe('Aglaé')); assert.notEqual(graineDe('Aglaé'), graineDe('Barnabé'))
const coins = [[471, 111], [741, 106], [738, 477], [462, 479]], m = versCarre(coins)
coins.forEach(([x, y], i) => { const a = x / 887, b = y / 887, w = m[2] * a + m[5] * b + m[8], u = (m[0] * a + m[3] * b + m[6]) / w, v = (m[1] * a + m[4] * b + m[7]) / w; assert.ok(Math.abs(u - [0, 1, 1, 0][i]) < 1e-6 && Math.abs(v - [0, 0, 1, 1][i]) < 1e-6) })
console.log('arrivées : bon')
