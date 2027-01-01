import test from 'node:test'
import assert from 'node:assert/strict'
import { ranger } from './invite.js'
const P = { portrait: { width: 600, height: 800 }, paysage: { width: 900, height: 600 }, carre: { width: 500, height: 500 }, large: { width: 1600, height: 600 } }
const ZONES = [{ x: 60, y: 96, l: 1800, h: 414 }, { x: 60, y: 96, l: 1800, h: 336 }, { x: 740, y: 40, l: 1140, h: 890 }, { x: 50, y: 262, l: 840, h: 788 }]
/** La boîte d'une photo avec son bord blanc, penchée de 0,045 radian. */
const boite = (p) => { const l = p.l + 18, h = p.h + 18, L = l + h * 0.045, M = h + l * 0.045; return [p.x - L / 2, p.y - M / 2, p.x + L / 2, p.y + M / 2] }
test('les photos tiennent dans la zone et ne se touchent jamais', () => {
  const f = Object.values(P)
  for (const zone of ZONES) for (let n = 1; n <= 4; n++) for (let k = 0; k < 4 ** n; k++) {
    const photos = Array.from({ length: n }, (_, j) => f[Math.floor(k / 4 ** j) % 4]), R = ranger(photos, zone), B = R.map(boite)
    assert.equal(R.length, n)
    R.forEach((p, j) => assert.ok(Math.abs(p.l / p.h - photos[j].width / photos[j].height) < 1e-6, 'photo entière'))
    B.forEach(([a, b, c, d], i) => {
      assert.ok(a >= zone.x - 1 && b >= zone.y - 1 && c <= zone.x + zone.l + 1 && d <= zone.y + zone.h + 1, JSON.stringify([zone, k, n, B[i]]))
      B.slice(i + 1).forEach(([e, g, h, m]) => assert.ok(c <= e || h <= a || d <= g || m <= b, `se touchent ${n} ${k}`))
    })
  }
})
