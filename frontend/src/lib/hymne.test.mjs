// Tests de lib/hymne.js : node --test frontend/src/lib/hymne.test.mjs
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { HYMNE, MESURE, planDefile, morceaux, deroule, cartonA, partieA, assembler } from './hymne.js'

const pays = (n, speciaux = []) => Array.from({ length: n }, (_, i) => ({ code: 'P' + i, statut: speciaux.includes(i) ? (i === speciaux.at(-1) ? 'hote' : 'big5') : '' }))
const duree = (m) => m.reduce((s, [a, b]) => s + (b - a), 0)

test('22 pays : un par mesure, musique telle quelle', () => {
  const p = planDefile(pays(22))
  assert.equal(p.cartons.length, 22); assert.equal(p.delta, 0)
  assert.deepEqual(morceaux(0), [[0, HYMNE.duree]])
})

test('finale de 26 avec Big 5 et hôte : deux cartons de trois, à la fin, sans toucher la musique', () => {
  const liste = pays(26, [3, 8, 12, 17, 21, 25])
  const p = planDefile(liste)
  assert.equal(p.cartons.length, 22); assert.equal(p.delta, 0); assert.equal(p.gagnees, 4)
  assert.deepEqual(p.cartons.slice(-2).map((c) => c.pays.length), [3, 3])
  assert.ok(p.cartons.slice(0, 20).every((c) => !c.groupe && !['big5', 'hote'].includes(c.pays[0].statut)))
})

test('23, 24, 25 pays : une, deux, trois mesures gagnées', () => {
  for (const [n, g] of [[23, 1], [24, 2], [25, 3]]) {
    const p = planDefile(pays(n, [0, 1, 2, 3, 4, 5]))
    assert.equal(p.gagnees, g); assert.equal(p.cartons.length, 22); assert.equal(p.delta, 0)
    assert.ok(p.cartons.every((c) => c.pays.length <= 3))
  }
})

test('27 pays (Vienne 2015) : quatre gagnées, la musique s\'allonge d\'une mesure', () => {
  const p = planDefile(pays(27, [0, 1, 2, 3, 4, 5]))
  assert.equal(p.gagnees, 4); assert.equal(p.delta, 1); assert.equal(p.cartons.length, 23)
  assert.ok(Math.abs(duree(morceaux(1)) - (HYMNE.duree + MESURE)) < 2)
})

test('Intervision, 23 pays sans Big 5 : la musique s\'allonge, aucun regroupement', () => {
  const p = planDefile(pays(23))
  assert.equal(p.gagnees, 0); assert.equal(p.delta, 1); assert.ok(p.cartons.every((c) => !c.groupe))
})

test('demi-finale de 15 pays : sept mesures retirées', () => {
  const p = planDefile(pays(15))
  assert.equal(p.delta, -7)
  const m = morceaux(-7)
  assert.ok(Math.abs(duree(m) - (HYMNE.duree - 7 * MESURE)) < 2)
  // les raccords tombent sur les mesures du défilé
  for (const [a, b] of m) for (const t of [a, b]) if (t > HYMNE.drop && t < HYMNE.finDefile) assert.ok(Math.abs(((t - HYMNE.drop) / MESURE) % 1) < 0.01 || Math.abs(((t - HYMNE.drop) / MESURE) % 1 - 1) < 0.01)
})

test('très peu de pays : seize mesures retirées au plus', () => {
  assert.equal(planDefile(pays(3)).delta, -16)
  assert.ok(Math.abs(duree(morceaux(-16)) - (HYMNE.duree - 16 * MESURE)) < 3)
})

test('le déroulé suit la musique adaptée et le décalage', () => {
  const d = deroule(pays(15), 120)
  assert.equal(d.drop, HYMNE.drop + 120)
  assert.ok(Math.abs(d.finDefile - (HYMNE.finDefile - 7 * MESURE + 120)) < 1e-6)
  assert.equal(cartonA(d, d.drop + 1), 0)
  assert.equal(cartonA(d, d.finDefile - 1), 14)
  assert.equal(partieA(d, d.invites.titre + 1), 'invites')
  assert.equal(partieA(d, d.accord), 'final')
  assert.ok(d.reperes.zooms < d.reperes.convergence && d.reperes.convergence < d.reperes.plongee)
})

test('assembler : longueur et fondus aux raccords', () => {
  const taux = 1000, n = HYMNE.duree
  const c = [new Float32Array(n).fill(1)]
  const m = morceaux(-3)
  const { canaux } = assembler(c, taux, m)
  assert.equal(canaux[0].length, duree(m) - 12 * (m.length - 1))
  assert.ok(canaux.every((x) => x.every((v) => v <= 1.0001)))
})

test('1.29.1 : « En compétition ce soir » entre le logo et le drop, décalé avec le réglage', () => {
  const d = deroule(Array.from({ length: 22 }, (_, i) => ({ code: 'P' + i, statut: '' })), 250)
  assert.ok(d.montee < d.competition && d.competition < d.drop)
  assert.equal(d.competition, HYMNE.competition + 250)
})
