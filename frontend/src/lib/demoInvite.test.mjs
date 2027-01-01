// 1.75 : la soirée de la démo suit les règles du serveur : ordre d'après les notes, à la main, envoi rouvert.
import assert from 'node:assert/strict'
import test from 'node:test'
import { creerSoiree, ETAPES } from './demoInvite.js'

const donnees = () => ({ soiree: { nom: 'D', concours: 'Eurovision', annee: 2027, emission: 'finale', images: {},
  chansons: Array.from({ length: 12 }, (_, k) => ({ id: k + 1, ordre: k + 1, pays: `P${k}`, code_pays: 'SE', artiste: 'A', titre: 'T' })),
  participants: Array.from({ length: 10 }, (_, k) => ({ id: k + 1, prenom: `I${k + 1}`, jury: false })) } })
const moi = (s) => s.repondre('GET', 'etat').corps.moi

test('chaque étape s’ouvre avec ce qu’il faut', () => {
  const vus = ETAPES.map((x) => { const s = creerSoiree(donnees(), x.cle), m = moi(s); return m ? Object.keys(m.notes).length : null })
  assert.deepEqual(vus, [null, 8, 8, 12, 12, 12])
  assert.equal(moi(creerSoiree(donnees(), 'envoye')).etat, 'envoye')
})

test('les notes rangent ; à égalité le petit plus ; à la main, rien ne bouge et la nouvelle venue se place', () => {
  const s = creerSoiree(donnees(), 'qui')
  assert.equal(s.repondre('PUT', 'note', { chanson_id: 1, valeur: 5 }).statut, 403)
  s.repondre('POST', 'prenom', { participation_id: 2 })
  assert.equal(s.repondre('POST', 'envoyer').statut, 409)
  for (const [c, v, plus] of [[1, 10], [2, 12], [3, 10, ['voix']]]) s.repondre('PUT', 'note', { chanson_id: c, valeur: v, plus })
  assert.deepEqual(moi(s).classement, [2, 3, 1])
  s.repondre('PUT', 'classement', { ordre: [1, 2, 3] })
  s.repondre('PUT', 'note', { chanson_id: 4, valeur: 11 })
  assert.deepEqual([moi(s).classement, moi(s).classement_main], [[4, 1, 2, 3], true])
  s.repondre('POST', 'envoyer'); assert.equal(moi(s).etat, 'envoye')
  s.repondre('PUT', 'note', { chanson_id: 4, valeur: null }); assert.deepEqual([moi(s).etat, moi(s).classement], ['en_cours', [1, 2, 3]])
  s.repondre('PUT', 'classement', { auto: true }); assert.deepEqual(moi(s).classement, [2, 3, 1])
})
