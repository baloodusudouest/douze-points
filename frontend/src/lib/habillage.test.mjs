// 1.51 : un habillage se prend en direct, et le film d'une soirée se dessine dans le sien sans toucher à celui de l'écran.
import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { test } from 'node:test'
import * as H from './habillage.js'

const DOSSIER = new URL('../../../app/habillages/', import.meta.url)
const lire = (id) => ({ id, donnees: JSON.parse(readFileSync(new URL(`${id}.json`, DOSSIER), 'utf8')) })
const EDITIONS = readdirSync(DOSSIER).filter((f) => f.endsWith('.json')).map((f) => f.replace('.json', '')).filter((f) => /^\d{4}-/.test(f) && !/-(photo|3d)$/.test(f))          // 1.59 : ceux à photo, 1.64 : et ceux en 3D, ont une mise en scène en plus (spectacles/spectacles.test.mjs)

test('le film se dessine dans son habillage, l’écran garde le sien', () => {
  const ecran = lire('2024-malmo'), film = lire('2026-vienne'), vus = []
  H.suivre(() => vus.push(H.ID))
  assert.equal(H.adopter(ecran.id, ecran.donnees), true)
  assert.equal(H.sous(film, () => `${H.ID} ${H.E.nom}`), '2026-vienne 2026 Vienne')
  assert.equal(H.ID, '2024-malmo'); assert.equal(H.E, ecran.donnees)
  assert.equal(H.sous(null, () => H.E === H.DEPART), true)
  assert.throws(() => H.sous(film, () => { throw new Error('panne') })); assert.equal(H.ID, '2024-malmo')
  H.adopter('', null); assert.equal(H.E, H.DEPART); assert.equal(vus.at(-1), '')
})

test('un habillage en panne revient aux cœurs, et n’est pas repris', () => {
  const h = lire('2018-lisbonne'), dire = console.warn; console.warn = () => {}
  H.suivreServeur(h); assert.equal(H.ID, h.id)
  H.secours('essai'); assert.equal(H.ID, '')
  assert.equal(H.suivreServeur(h), false); assert.equal(H.ID, ''); console.warn = dire
})

test('les dix-huit éditions ont le même gabarit, et chacune son monde', () => {
  const cles = (o) => (Array.isArray(o) ? o.length : o && typeof o === 'object' ? Object.fromEntries(Object.entries(o).filter(([k]) => !['vif', 'sources', 'matiere'].includes(k)).map(([k, v]) => [k, cles(v)])) : typeof o)
  const modele = JSON.stringify(cles(lire('2026-vienne').donnees)), mondes = new Set()
  assert.equal(EDITIONS.length, 18)
  for (const id of EDITIONS) { const { donnees } = lire(id); assert.equal(JSON.stringify(cles(donnees)), modele, id); mondes.add(donnees.decor.nom) }
  assert.equal(mondes.size, 18)
})

test('un habillage collé emprunte un monde avec ses couleurs, et rend les siennes à l’édition', () => {
  const vienne = lire('2026-vienne'), donnees = JSON.parse(readFileSync(new URL('../../../tests/donnees/strates-de-vienne.json', import.meta.url), 'utf8'))
  const { decor, textes, motif } = vienne.donnees, style = { id: 'style-x', donnees: { ...donnees, natif: { decor, textes, motif } } }
  const [r, v, b] = H.rvb(donnees.decor.attente[1])
  H.sous(style, () => {
    const proche = H.nuance(H.rvb(decor.attente[1])); assert.ok(Math.hypot(proche[0] - r, proche[1] - v, proche[2] - b) < 12, String(proche))
    assert.equal(H.nuance('#ffffff'), 'rgb(255,255,255)'); assert.equal(H.nuance('rgba(0,0,0,.4)'), 'rgba(0,0,0,.4)')
    assert.equal(H.enNatif(() => H.C.nuit.join()), H.rvb(decor.nuit).join()); assert.equal(H.C.nuit.join(), H.rvb(donnees.decor.nuit).join())
    assert.equal(H.enVrai(() => H.nuance('#123456')), '#123456')
  })
  H.sous(vienne, () => assert.equal(H.nuance('#123456'), '#123456')); assert.equal(H.nuance('#123456'), '#123456')
})
