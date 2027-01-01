import assert from 'node:assert/strict'
import { courbe, SACHET } from './sachet.js'

const base = courbe(null)
assert.ok(base.pareil && base.fin === 13000 && base.pose === 11180)
for (const t of [0, 1234, 3900, 6500, 9999, 11180, 13000, 13500]) assert.ok(Math.abs(base.visuel(t) - t) < 1e-6, String(t))

const r = { dechire: 3430, sort: 3900, visage: 7260, envol: 11020, pose: 12290 }, c = courbe(r)
assert.ok(!c.pareil && c.fin === 14110)
for (const [k, t] of Object.entries(r)) assert.ok(Math.abs(c.visuel(t) - SACHET[k]) < 1e-6, k)          // chaque moment tombe sur son repère
let avant = -1
for (let t = 0; t <= c.fin; t += 10) { const v = c.visuel(t); assert.ok(v > avant); avant = v }           // jamais en arrière
assert.ok(Math.abs(c.visuel(c.fin) - 13000) < 1e-6)
assert.ok(courbe({ visage: 1000 }).pareil && courbe({ pose: 'x' }).pareil)                               // des repères faux : ceux de l'appli
console.log('ok')
