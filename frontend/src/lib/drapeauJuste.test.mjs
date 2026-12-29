import assert from 'node:assert/strict'
import { test } from 'node:test'
import { lireJuste } from './drapeauJuste.js'

test('tout l’écran : le drapeau déborde un peu en haut et en bas, le milieu reste au milieu', () => {
  assert.equal(lireJuste(0.5, 16 / 9)[0], 0.5)
  const [haut] = lireJuste(0, 16 / 9), [bas] = lireJuste(1, 16 / 9)
  assert.ok(haut > 0.05 && haut < 0.1 && Math.abs(haut + bas - 1) < 1e-9)
})
test('une marche haute : le drapeau entier, sur un socle', () => {
  const r = 0.6, part = r / (4 / 3)
  assert.ok(Math.abs(lireJuste(part * 0.999, r)[0] - 1) < 0.01 && lireJuste(part * 0.5, r)[1] === 1)
  assert.equal(lireJuste(part * 1.25, r)[1], 0)
})
