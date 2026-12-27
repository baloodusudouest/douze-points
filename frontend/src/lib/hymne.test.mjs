// Tests de lib/hymne.js : node --test frontend/src/lib/hymne.test.mjs
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { HYMNE, MESURE, planDefile, deroule, cartonA, partieA } from './hymne.js'

const pays = (n, speciaux = []) => Array.from({ length: n }, (_, i) => ({ code: 'P' + i, statut: speciaux.includes(i) ? (i === speciaux.at(-1) ? 'hote' : 'big5') : '' }))
const TEMPS = HYMNE.mesures * 4

test('22 écrans : une mesure chacun', () => {
  const p = planDefile(pays(22))
  assert.equal(p.cartons.length, 22); assert.ok(p.cartons.every((c) => c.temps === 4))
})

test('1.54.0 : la musique reste entière quel que soit le nombre de pays ; les écrans se partagent ses temps', () => {
  for (let n = 1; n <= 43; n++) for (const speciaux of [[], [0], [0, 1, 2, 3, n - 1].filter((x, i, t) => x < n && x >= 0 && t.indexOf(x) === i)]) {
    const p = planDefile(pays(n, speciaux)), d = deroule(pays(n, speciaux))
    assert.equal(p.cartons.reduce((x, c) => x + c.temps, 0), TEMPS, `${n} pays`)
    const seuls = p.cartons.filter((c) => !c.groupe).map((c) => c.temps)
    assert.ok(Math.min(...p.cartons.map((c) => c.temps)) >= 2); if (seuls.length) assert.ok(Math.max(...seuls) - Math.min(...seuls) <= 1)
    assert.equal(d.fin, HYMNE.duree); assert.equal(d.finDefile, HYMNE.finDefile); assert.equal(d.cartonsA[0], HYMNE.drop)
    for (const a of d.cartonsA) assert.ok(Math.abs((((a - HYMNE.drop) / MESURE) * 4) % 1 - 0.5) > 0.49)       // chacun sur un temps
  }
})

test('1.40 : Big 5 et hôte sur un seul écran, à la fin', () => {
  for (const [n, temps] of [[27, 8], [26, 8], [25, 12], [24, 16]]) {      // 27 pays : 21 + l'écran commun, un peu plus vite
    const p = planDefile(pays(n, [0, 3, 4, 8, 9, n - 1])), c = p.cartons.at(-1)
    assert.equal(p.cartons.length, n - 6 + 1); assert.equal(c.pays.length, 6); assert.ok(c.groupe)
    assert.equal(c.temps, temps, `${n} pays`)
    assert.ok(p.cartons.slice(0, -1).every((x) => x.pays.length === 1 && !x.pays[0].statut))
  }
})

test('1.40 : le temps de l\'écran commun suit le tempo', () => {
  const d = deroule(pays(26, [0, 1, 2, 3, 4, 5]))
  assert.equal(cartonA(d, d.cartonsA[20] - 1), 19); assert.equal(cartonA(d, d.cartonsA[20] + 1), 20); assert.equal(cartonA(d, d.finDefile - 1), 20)
  assert.ok(Math.abs(d.finDefile - d.cartonsA[20] - 2 * MESURE) < 5)
})

test('deux pays marqués : un écran commun ; un seul : dans le défilé', () => {
  assert.equal(planDefile(pays(12, [1, 2])).cartons.at(-1).pays.length, 2)
  assert.ok(planDefile(pays(12, [1])).cartons.every((c) => !c.groupe))
})

test('le déroulé suit le décalage', () => {
  const d = deroule(pays(15), 120)
  assert.equal(d.drop, HYMNE.drop + 120); assert.equal(d.finDefile, HYMNE.finDefile + 120)
  assert.equal(cartonA(d, d.drop + 1), 0); assert.equal(cartonA(d, d.finDefile - 1), 14)
  assert.equal(partieA(d, d.invites.titre + 1), 'invites'); assert.equal(partieA(d, d.accord), 'final')
  assert.ok(d.reperes.zooms < d.reperes.convergence && d.reperes.convergence < d.reperes.plongee)
})

test('1.29.1 : « En compétition ce soir » entre le logo et le drop, décalé avec le réglage', () => {
  const d = deroule(Array.from({ length: 22 }, (_, i) => ({ code: 'P' + i, statut: '' })), 250)
  assert.ok(d.montee < d.competition && d.competition < d.drop)
  assert.equal(d.competition, HYMNE.competition + 250)
})

test('1.31 : repères calés appliqués aux écrans', async () => {
  const { appliquerReperes, reperesDeBase, HYMNE_BASE } = await import('./hymne.js')
  const p = Array.from({ length: 20 }, (_, i) => ({ code: 'P' + i, statut: '' }))
  const d = deroule(p, 0, { drop: 18000, finDefile: 55000, competition: 14000, cartes: 61000, finCartes: 81000, coups: [300, 900], cesoir: 250 })
  assert.equal(d.drop, 18000); assert.equal(d.competition, 14000); assert.equal(d.invites.cartes - d.invites.titre, 61000 - 55000)
  assert.deepEqual(d.coups.slice(0, 3), [250, 300, 900])
  const faux = deroule(p, 0, { drop: 50000, finDefile: 50100, cartes: 9e9 })  // incohérent : les repères de l'appli
  assert.equal(faux.drop, HYMNE_BASE.drop); assert.equal(faux.invites.cartes - faux.invites.titre, HYMNE_BASE.invites.cartes - HYMNE_BASE.invites.titre + 0 + (HYMNE_BASE.finDefile - HYMNE_BASE.finDefile))
  appliquerReperes(null)
  assert.equal(HYMNE.drop, HYMNE_BASE.drop); assert.equal(reperesDeBase().cesoir, HYMNE_BASE.coups[0])
})
