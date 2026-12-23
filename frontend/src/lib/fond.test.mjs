import test from 'node:test'
import assert from 'node:assert/strict'
import { bandes, etatFond, peintreFond, planFond, vif, OR, ROSE } from './fond.js'

const R = [255, 64, 77], B = [21, 128, 255], W = [255, 235, 210]
const reperes = { jury: 10000, public: 23000, revelation: 122000, remontee: 135000, victoire: 149650, podium: 154650, fin: 168000 }
const d = {
  marche: { jures: [1], public: [5, 6, 7] }, classement: [{ chanson: 6 }],
  invites: [{ id: 1, points: [{ chanson: 5, points: 12 }] }, { id: 2, points: [{ chanson: 6, points: 12 }, { chanson: 5, points: 3 }] }],
  bords: { reperes, debuts: [0, 10, 23, 72.5, 122, 154.65, 168],
           drapeaux: { 5: { couleurs: [R, B, W], sens: 'horizontal' }, 6: { couleurs: [B, W, R], sens: 'vertical' }, 7: { couleurs: [W, R], sens: 'horizontal' } } },
}
const tissuDe = (id) => bandes(d.bords.drapeaux[id])
const proche = (a, b, e = 80) => a.every((x, i) => Math.abs(x - b[i]) < e)
const image = (etat, h = 0, L = 160, H = 90) => { const im = peintreFond(L, H)(etat, tissuDe, h); return (x, y) => [...im.slice((y * L + x) * 4, (y * L + x) * 4 + 3)] }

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

test('la peinture : le drapeau dans son sens, un passage par la gauche, du rose uni', () => {
  const plan = planFond(d), serbie = image(etatFond(30, plan)), france = image(etatFond(80, plan))
  assert.ok(proche(serbie(80, 3), R) && proche(serbie(4, 45), B) && proche(serbie(80, 86), W), [serbie(80, 3), serbie(4, 45), serbie(80, 86)])
  assert.ok(proche(france(4, 45), B) && proche(france(80, 45), W) && proche(france(155, 45), R))
  const milieu = image({ ...etatFond(80, plan), de: 5, passage: 0.5 })
  assert.ok(proche(milieu(4, 5), B) && proche(milieu(155, 5), R))                 // à gauche le nouveau, à droite l'ancien
  assert.ok(proche(image({ de: 'rose', vers: 'rose', passage: 1, force: 1, teinte: OR, dose: 0 })(80, 45), ROSE, 60))
})

test("assez léger : une image en moins de 60 ms, même sur un serveur sans carte graphique", () => {
  const peindre = peintreFond(640, 360), e = etatFond(80, planFond(d)), tx = bandes(d.bords.drapeaux[6])
  for (let i = 0; i < 10; i++) peindre(e, () => tx, i)
  const t0 = performance.now(); for (let i = 0; i < 20; i++) peindre(e, () => tx, i / 30)
  const ms = (performance.now() - t0) / 20
  console.log(`une image 640 × 360 : ${ms.toFixed(1)} ms`)
  assert.ok(ms < 60, `${ms} ms`)
})
