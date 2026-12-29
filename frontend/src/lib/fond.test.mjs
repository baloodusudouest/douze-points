import test from 'node:test'
import assert from 'node:assert/strict'
import { bandes, etatFond, heureDuStop, planFond, vif, OR } from './fond.js'

const R = [255, 64, 77], B = [21, 128, 255], W = [255, 235, 210]
const reperes = { jury: 10000, public: 23000, revelation: 122000, remontee: 135000, victoire: 149650, podium: 154650, fin: 168000 }
const d = {
  marche: { jures: [1], public: [5, 6, 7] }, classement: [{ chanson: 6 }],
  invites: [{ id: 1, points: [{ chanson: 5, points: 12 }] }, { id: 2, points: [{ chanson: 6, points: 12 }, { chanson: 5, points: 3 }] }],
  bords: { reperes, debuts: [0, 10, 23, 72.5, 122, 154.65, 168],
           drapeaux: { 5: { couleurs: [R, B, W], sens: 'horizontal' }, 6: { couleurs: [B, W, R], sens: 'vertical' }, 7: { couleurs: [W, R], sens: 'horizontal' } } },
}

test('une couleur sombre devient vive sans changer de teinte ; le noir, une lueur', () => {
  const [r, v, b] = vif(10, 60, 120)
  assert.ok(Math.abs(b - 225) < 1 && Math.abs(v / b - 0.5) < 0.01 && Math.abs(r / b - 1 / 12) < 0.01)
  assert.deepEqual(vif(0, 0, 0), [38, 38, 38]); assert.deepEqual(vif(255, 255, 255), [255, 255, 255])
})

test('le pays qui reçoit, doré pour un 12 du public', () => {
  const plan = planFond(d)
  assert.deepEqual(plan.pays.map((p) => [p.id, p.debut, p.total, p.douze]), [[5, 23, 3, false], [6, 72.5, 12, true]])     // le 12 du jury ne compte pas
  assert.deepEqual([etatFond(23.1, plan).de, etatFond(23.1, plan).vers], ['bleu', 5])
  assert.deepEqual([etatFond(72.6, plan).de, etatFond(72.6, plan).vers, etatFond(74, plan).passage], [5, 6, 1])
  const or = etatFond(72.5 + 1.36, plan)
  assert.ok(or.teinte === OR && or.dose > 0.85)
  assert.ok(etatFond(24.4, plan).dose < 0.25)
})

test('le gagnant ne se voit pas avant la victoire', () => {
  const plan = planFond(d), autre = { ...plan, gagnant: 5 }
  for (let t = 0; t < 149.6; t += 0.1) assert.deepEqual(etatFond(t, plan), etatFond(t, autre))
  assert.equal(etatFond(150.5, plan).vers, 6)
})

test('assez fort pour allumer les lampes (seuil vu sur la vraie Sync Box : 0,6), sauf entre deux chiffres du compte', () => {
  const plan = planFond(d)
  for (let t = 0.7; t < 175; t += 0.05) {
    const { force, passage, dose } = etatFond(t, plan)
    assert.ok([force, passage, dose].every((x) => x >= 0 && x <= 1), t)
    if (t < 122 || t >= 128) assert.ok(force >= 0.6, `à ${t} : ${force}`)
  }
  assert.ok(etatFond(122.9, plan).force < 0.3 && etatFond(123, plan).force > 0.95)
})

test('calme : ni éclat, ni battement, ni passage', () => {
  const plan = planFond(d)
  for (let t = 11; t < 175; t += 0.1) { const e = etatFond(t, plan, { calme: true }); assert.ok(e.dose === 0 && e.passage === 1 && e.force >= 0.6, t) }
})

test('sans jury, ou avec un seul pays', () => {
  const sans = planFond({ ...d, marche: { jures: [], public: [5, 6, 7] }, bords: { ...d.bords, debuts: [0, 10, 66, 122, 154.65, 168] } })
  assert.equal(sans.pays[0].debut, 10); assert.equal(etatFond(10.1, sans).de, 'rose')
  const un = planFond({ ...d, marche: { jures: [1], public: [5] }, bords: { ...d.bords, debuts: [0, 10, 122, 154.65, 168] } })
  for (let t = 0; t < 170; t += 1) assert.ok(Number.isFinite(etatFond(t, un).force))
})

test('les bandes de secours, dans le sens du drapeau', () => {
  const v = bandes(d.bords.drapeaux[6]), h = bandes(d.bords.drapeaux[5]), lu = ({ L, p }, x, y) => [...p.slice((y * L + x) * 3, (y * L + x) * 3 + 3)]
  assert.deepEqual([lu(v, 1, 13), lu(v, 46, 13)], [vif(...B), vif(...R)].map((c) => c.map(Math.round)))
  assert.deepEqual(lu(h, 24, 1), vif(...R).map(Math.round))
})

test('« Stop voting now! » : le décor ralentit à chaque mot, puis ne bouge plus à « now! »', () => {
  const v = (t) => (heureDuStop(t + 0.01) - heureDuStop(t)) / 0.01
  let avant = 1.001
  for (const t of [0.1, 1, 1.6, 2.2, 3, 3.7, 4.4]) { const x = v(t); assert.ok(x < avant && x > 0, `${t} : ${x}`); avant = x }
  assert.equal(heureDuStop(4.8), heureDuStop(9))
})
