import assert from 'node:assert/strict'
import { test } from 'node:test'
import { vusDeRotterdam } from './capitales.js'
const cap = (l, c) => l.find((p) => p.code === c)
test('les pays sont dans leur vraie direction, vus de Rotterdam', () => {
  const l = vusDeRotterdam(['SE', 'FR', 'IE', 'UA', 'PT', 'NL', 'XX', 'SE'])
  assert.equal(l.length, 5)                                            // sans doublon, ni l'hôte, ni un inconnu
  const entre = (c, a, b) => assert.ok(cap(l, c).cap > a && cap(l, c).cap < b, `${c} ${cap(l, c).cap}`)
  entre('SE', 30, 60); entre('UA', 70, 100); entre('FR', 185, 215); entre('PT', 215, 240); entre('IE', 270, 300)
  assert.ok(Math.abs(cap(l, 'FR').km - 372) < 15 && cap(l, 'UA').km > 1700)
})
test('une liste vide ou trop courte : les participants de 2021 ; jamais deux éclats l\'un sur l\'autre', () => {
  for (const codes of [[], ['SE']]) { const l = vusDeRotterdam(codes); assert.ok(l.length > 35); l.slice(1).forEach((p, i) => assert.ok(p.cap - l[i].cap > 3, p.code)) }
})
