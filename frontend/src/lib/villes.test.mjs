import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { annuaire, cleVille } from './villes.js'

const { noms, trouver } = annuaire(JSON.parse(readFileSync(new URL('../../../app/villes.json', import.meta.url), 'utf-8')))

test('le pays d’une ville, quelle que soit son écriture', () => {
  for (const [v, c] of [['Vienna', 'AT'], ['  vienne ', 'AT'], ['MALMO', 'SE'], ['Bærum', 'NO'], ['lodz', 'PL'], ['tel aviv', 'IL'], ['Saint Etienne', 'FR'], ['st gallen', 'CH'], ['İstanbul', 'TR'], ['Tromso', 'NO'], ['Trifouilly', ''], ['', '']])
    assert.equal(trouver(v), c, v)
  assert.ok(noms.length > 400); assert.equal(cleVille("L’Aquila-Ville"), 'l aquila ville')
})
