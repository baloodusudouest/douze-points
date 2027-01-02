// 1.59 : de la soirée aux scènes : les bons totaux, le bon ordre, et chaque instant de la musique a son moment.
import test from 'node:test'
import assert from 'node:assert/strict'
import { deDevoilement, allure, deOuverture, M, motDe, voituresDe } from './donnees.js'
import { momentDevoilement, tempsPodium } from './temps.js'

const chansons = [1, 2, 3, 4].map((id) => ({ id, pays: `Pays ${id}`, code: 'xx', artiste: '', titre: '' }))
const invites = [{ id: 7, prenom: 'A', points: [{ chanson: 1, points: 12 }, { chanson: 2, points: 10 }] }, { id: 8, prenom: 'B', points: [{ chanson: 3, points: 12 }, { chanson: 2, points: 10 }, { chanson: 1, points: 8 }] }]
const soiree = (jures) => ({ chansons, invites, marche: { jures, public: [4, 3, 2, 1] }, classement: [1, 2, 3, 4].map((chanson, i) => ({ chanson, rang: i + 1 })) })

test('le dévoilement : points du jury et du public, dernier pays, ceux qui sont devant', () => {
  const D = deDevoilement(soiree([7]), (c) => c.code)
  assert.deepEqual(D.pays.map((p) => [p.jury, p.pub, p.total]), [[12, 8, 20], [10, 10, 20], [0, 12, 12], [0, 0, 0]])
  assert.deepEqual([D.dernier, D.gagne, D.appels, D.devant], [0, true, [3, 2, 1], [1]])
  assert.deepEqual([D.pays[0].douze, D.pays[2].douze, D.gens[0].jury], [[0], [1], true])
  assert.equal(deDevoilement(soiree([]), (c) => c.code).avecJury, false)
})
test('chaque instant de la musique a son moment, dans l’ordre, sans trou', () => {
  const D = deDevoilement(soiree([7]), (c) => c.code), rep = { jury: 10, public: 23, revelation: 122, remontee: 135, victoire: 149.65, podium: 154.65, fin: 168 }
  const plan = { rep, pays: [23, 56, 89].map((debut) => ({ debut })) }, vus = []
  for (let s = 0; s < 168; s += 0.25) { const q = momentDevoilement(s, plan, D); assert.ok(Number.isFinite(q.t), `${s}`); if (vus.at(-1) !== q.m) vus.push(q.m) }
  assert.deepEqual(vus, [M.stop, M.jury, M.public, M.rebours, M.remontee, M.vainqueur, M.podium])
  assert.ok(Math.abs(momentDevoilement(56, plan, D).t - 4.1) < 0.01 && momentDevoilement(121.99, plan, D).t < 12.3)
  assert.ok(momentDevoilement(130, plan, D).t < 0 && momentDevoilement(135, plan, D).t === 0)
})
test('l’ouverture : le pays hôte, même absent du défilé, et le mot des grandes lettres', () => {
  const p = { code: 'se', nom: 'Suède', artiste: '', titre: '' }, D = deOuverture({ hote: { code: 'BG' }, titre_lignes: ['Eurovision Song Contest', 'Burgas 2027', 'Demi-finale 1'], invites: [] }, [{ pays: [p] }])
  assert.deepEqual([D.defile.flat(), D.pays[D.hote].nom, D.mot], [[0], 'Bulgarie', 'DEMI-FINALE 1'])
  assert.equal(motDe(['Une étape au nom vraiment trop long']), 'CE SOIR')
})
test('les Big 5 et le pays hôte montent ensemble : une ou deux voitures, chacun une fois', () => {
  for (let n = 1; n <= 6; n++) {
    const v = voituresDe([{ pays: [1] }, { pays: Array(n).fill(0) }])
    assert.equal(v[1].length, n > 3 ? 2 : 1); assert.deepEqual(v.flat(2), Array.from({ length: n + 1 }, (_, i) => i)); assert.ok(v[1].every((q) => q.length <= 3))
  }
  let avant = -1
  for (let u = 0; u <= 1; u += 0.01) { const e = allure(u, 2); assert.ok(e > avant && e <= 1.0001); avant = e }
})

test('le vainqueur est au podium avant la moitié, quelle que soit la musique', () => {
  for (const duree of [9.6, 10.7, 11, 13.35, 20]) {
    const quand = (v) => { let u = 0; while (tempsPodium(u, duree) < v) u += 0.01; return u }
    assert.ok(quand(6.2) <= Math.max(6.21, duree / 2) && quand(6.2) < duree - 4, `${duree} : ${quand(6.2)}`)
    for (let u = 0; u < duree; u += 0.1) assert.ok(tempsPodium(u + 0.1, duree) > tempsPodium(u, duree))
  }
  assert.equal(tempsPodium(5, 13.35), 5)
})
