// 1.69 : la remontée sur le fleuve, les rivières des invités, les prénoms du jury.
import assert from 'node:assert/strict'
import test from 'node:test'
globalThis.document ??= { createElement: () => ({ getContext: () => ({}) }) }
const { poser } = await import('./outils.js'), { bassinDe, etape, lignes, rangs, score } = await import('./carte.js'), { bandes, INVITES } = await import('./couleurs.js')
const soiree = (points, dernier) => {
  const PAYS = points.map(([jury, pub], i) => ({ i, code: 'fr', c: [], jury, pub, total: jury + pub })), idx = PAYS.map((_, i) => i), classement = [...idx].sort((a, b) => PAYS[b].total - PAYS[a].total)
  const D = { dernier, classement, gagne: classement[0] === dernier, devant: idx.filter((i) => i !== dernier && PAYS[i].total > PAYS[dernier].jury).sort((a, b) => PAYS[a].total - PAYS[b].total) }
  poser(null, { D, PAYS, GENS: [], IM: {} }); return D
}
test('la remontée : sur la ligne d’un pays quand il a ses points, devant quand il l’a passé', () => {
  const D = soiree([[20, 30], [10, 12], [5, 25]], 0)
  assert.deepEqual(D.devant, [1, 2])
  assert.equal(etape(22, D.devant), 1); assert.equal(etape(30, D.devant), 2); assert.ok(etape(31, D.devant) > 2)
  assert.equal(score(0), 20); assert.equal(score(14), 50); assert.ok(score(12) <= 31)
})
test('personne devant : une descente droite, du jury au total', () => {
  const D = soiree([[40, 10], [3, 2]], 0)
  assert.deepEqual([etape(40, D.devant), etape(45, D.devant), etape(50, D.devant)], [0, 0.5, 1])
  soiree([[40, 0]], 0); assert.equal(Number.isFinite(etape(40, [])), true)
})
test('égalité : l’ordre du classement final', () => { const D = soiree([[1, 1], [2, 5], [2, 9]], 0); assert.deepEqual(rangs([4, 7, 7]), [2, 1, 0]); assert.equal(D.classement[0], 2) })
test('une rivière par invité, de huit à seize, chacune sa couleur', () => {
  for (const [n, m] of [[1, 8], [8, 8], [9, 9], [16, 16], [20, 16]]) assert.equal(bassinDe(n).length, m)
  assert.equal(new Set(INVITES).size, 16); assert.ok(bassinDe(16).every((r) => r.c.p.every(([x, y]) => Number.isFinite(x) && Number.isFinite(y))))
})
test('les prénoms du jury et les bandes des pays', () => {
  assert.deepEqual(lignes(['A', 'B', 'C', 'D']), ['A, B,', 'C et D']); assert.deepEqual(lignes(['A', 'B']), ['A et B']); assert.deepEqual(lignes([]), [''])
  assert.equal(bandes('FR')[1], '#FFFFFF'); assert.deepEqual(bandes('zz', { zz: ['rgb(255,0,16)', 'rgb(1,2,3)'] }), ['#ff0010', '#010203', '#ff0010'])
})
test('1.69.1 : un texte de l’appli ne dépasse jamais l’écran', async () => {
  const { Dessin, place } = await import('./dessin.js')
  assert.deepEqual([place(960, 'c'), place(90, 'g'), place(1860, 'd'), place(400, 'c')], [1760, 1750, 1780, 640])
  // une police très large : la taille baisse jusqu'à tenir
  let police = 0, large = 0
  const x = new Proxy({ measureText: (t) => ({ width: t.length * police }), fillText: (t) => { large = t.length * police } }, { get: (o, k) => o[k] ?? (() => {}), set: (o, k, v) => { if (k === 'font') police = +/([\d.]+)px/.exec(v)[1]; return true } })
  const d = new Dessin(x); d.rendu(99, 0); d.tx.T('En compétition', 960, 480, 190)
  assert.ok(large > 1700 && large <= 1761, String(large))
})
test('1.69.1 : la distance au bord d’une photo en cœur : dedans, dans le creux, sous l’épaule', async () => {
  const { ecartDecoupe } = await import('../../coeurs.js')
  assert.ok(ecartDecoupe(0.5, 0.5) < -0.2); assert.ok(ecartDecoupe(0.5, 0.02) > 0); assert.ok(ecartDecoupe(0.08, 0.9) > 0.15); assert.equal(ecartDecoupe(3, 3), 0.4)
})
