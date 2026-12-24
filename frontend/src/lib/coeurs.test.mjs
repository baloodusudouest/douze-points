import test from 'node:test'
import assert from 'node:assert/strict'
import { CASES, champAttente, champCouleurs, champFete, champRebours, chiffreA, front, GH, GL, masque, nouveauChamp } from './coeurs.js'
import { departsOndes, etatFond, partCoeurs } from './fond.js'

const blancs = (ch) => Uint8Array.from({ length: CASES }, (_, i) => (ch.couleur[i * 3 + 1] > 130 ? 1 : 0))
const rayon = (i) => Math.hypot((((i % GL) + 0.5) / GL - 0.5) * 16 / 9, (Math.floor(i / GL) + 0.5) / GH - 0.5)
const egaux = (a, b) => a.every((x, i) => x === b[i])

test('six chiffres différents, lisibles, loin des bords', () => {
  for (let c = 0; c < 6; c++) {
    const m = masque(c), n = m.reduce((a, b) => a + b, 0)
    assert.ok(n > 60 && n < 250, `${c} : ${n} cœurs`)
    for (let i = 0; i < CASES; i++) if (m[i]) assert.ok(rayon(i) < 0.47, `${c} dépasse`)
    for (let d = 0; d < c; d++) assert.ok(!egaux(m, masque(d)))
  }
  assert.deepEqual([0, 0.99, 1, 4.2, 5, 5.999].map(chiffreA), [5, 5, 4, 1, 0, 0])
})

test("« 12 points, la soirée » : vide et sombre derrière le texte, des couleurs vives au bord, une onde dorée au coup", () => {
  const ch = nouveauChamp(), somme = (i) => ch.couleur[i * 3] + ch.couleur[i * 3 + 1] + ch.couleur[i * 3 + 2]
  for (const s of [1, 2, 3.5]) {
    champFete(ch, s, [s])
    for (let i = 0; i < CASES; i++) {
      const u = Math.abs(((i % GL) + 0.5) / GL - 0.5), v = (Math.floor(i / GL) + 0.5) / GH
      if (u < 0.2 && v > 0.3 && v < 0.75) assert.ok(ch.taille[i] < 0.1 && somme(i) < 130, `${i} à ${s} s`)
      if (u > 0.47) assert.ok(ch.taille[i] > 0.3 && somme(i) > 200, `bord ${i} à ${s} s`)
    }
  }
  const bord = GL * 13 + 1
  champFete(ch, 2, []); const calme = ch.taille[bord]
  champFete(ch, 2, [rayon(bord) / 1.5]); assert.ok(ch.taille[bord] > calme + 0.2)
})

test("l'onde change le 5 en 4 : le 4 à l'intérieur, le 5 à l'extérieur, aucun cœur ne bouge", () => {
  const ch = nouveauChamp()
  for (const k of [0.15, 0.25, 0.35, 0.45]) {
    const vus = blancs(champRebours(ch, 1 + k, 0)), r = front(k)
    for (let i = 0; i < CASES; i++) if (Math.abs(rayon(i) - r) > 0.02) assert.equal(vus[i], masque(rayon(i) < r ? 4 : 5)[i], `case ${i} à ${k}`)
  }
})

test('chaque chiffre est entier au bout de 0,6 s et le reste, le premier naît du rouge', () => {
  const ch = nouveauChamp()
  assert.equal(blancs(champRebours(ch, 0, 0)).reduce((a, b) => a + b, 0), 0)
  for (let s = 0; s < 6; s++) for (const k of [0.6, 0.8, 0.99]) assert.ok(egaux(blancs(champRebours(ch, s + k, 3)), masque(5 - s)), `${5 - s} à ${k}`)
})

test('calme : le chiffre tout de suite, sans onde ni battement', () => {
  const a = champRebours(nouveauChamp(), 1.01, 0, { calme: true }), b = champRebours(nouveauChamp(), 1.9, 0, { calme: true })
  assert.ok(egaux(blancs(a), masque(4)) && egaux(a.taille, b.taille) && egaux(a.fond, b.fond))
})

test("l'attente laisse le centre vide ; une onde grossit et blanchit les cœurs", () => {
  const at = champAttente(nouveauChamp(), 7)
  for (let i = 0; i < CASES; i++) { assert.ok(at.taille[i] >= 0 && at.taille[i] < 1.4); if (rayon(i) < 0.2) assert.equal(at.taille[i], 0) }
  const rose = Uint8ClampedArray.from({ length: CASES * 4 }, (_, i) => [255, 40, 160, 255][i % 4])
  const sans = champCouleurs(nouveauChamp(), rose, 2), avec = champCouleurs(nouveauChamp(), rose, 2, [0.2])
  const i = 13 * GL + 24 + 8                                        // à 0,3 du centre : le front de l'onde
  assert.ok(avec.taille[i] > sans.taille[i] + 0.5 && avec.couleur[i * 3 + 1] > sans.couleur[i * 3 + 1] + 50)
})

test('quand les cœurs paraissent : « Stop voting », compte à rebours, podium, et rien pendant les pays ni la remontée', () => {
  const plan = { rep: { jury: 10, public: 23, revelation: 122, remontee: 135, victoire: 149.65, podium: 154.65, fin: 168 }, jury: true, pays: [], dernier: 1, gagnant: 2 }
  const vu = (t) => { const { scene, part } = partCoeurs(t, plan); return [scene, Math.round(part * 10) / 10] }
  assert.deepEqual([1, 9.9, 125, 127.9, 156].map(vu), [['stop', 1], ['stop', 1], ['rebours', 1], ['rebours', 1], ['podium', 1]])
  for (const t of [11, 30, 121.9, 128.5, 140, 154.6]) assert.equal(vu(t)[1], 0, t)
  assert.equal(departsOndes('stop', plan).length, 7); assert.equal(departsOndes('podium', plan)[0], 154.65)
  assert.ok(etatFond(160, plan).force >= 0.6)
})
