// 1.53 : l'enchaînement de « Voir animé » : chaque écran à son tour, les temps du dévoilement qui se suivent, rien demandé au serveur.
import assert from 'node:assert/strict'
import test from 'node:test'
import { creerVisite, SCENES } from './visite.js'

const debuts = [0, 9, ...Array.from({ length: 24 }, (_, k) => 17 + 3 * k), 89, 114.5, 134.5]
const donnees = () => ({
  soiree: { id: -1, participants: [1, 2, 3].map((id) => ({ id, prenom: `P${id}` })) },
  devoilement: { marche: { fin: 27 }, bords: { debuts }, podium_ms: 12000 },
  jumeaux: { duos: [{ cle: '1-2', photos: 0, photo: null, invites: [{ id: 1 }, { id: 2 }] }] },
  ouverture: { pays: [{ code: 'SE' }], invites: [{ id: 1 }] },
})
const place = (cle) => SCENES.findIndex((s) => s.cle === cle)
function partir() {
  let ms = 0
  const v = creerVisite(donnees(), { id: 'x', donnees: { nom: 'X' } }, () => ms)
  return { v, dans: (s) => { ms += s * 1000 } }
}

test('tous les écrans passent, dans l’ordre, et le dernier reste', () => {
  const { v, dans } = partir(), vus = []
  for (let k = 0; k < 3000; k++) { const { n } = v.etat(); if (vus.at(-1) !== n) vus.push(n); dans(0.1) }
  assert.deepEqual(vus, SCENES.map((_, k) => k))
  assert.equal(new Set(SCENES.map((s) => s.cle)).size, SCENES.length)
})

test('une arrivée se voit arriver, même si on va droit dessus', () => {
  const { v, dans } = partir(), la = () => v.lire('/api/soirees/-1').participants.filter((g) => g.arrive).length
  v.aller(place('arrivee')); assert.equal(la(), 0); dans(3); assert.equal(la(), 1)
  v.aller(place('arrivees')); assert.equal(la(), 1); dans(3); assert.equal(la(), 3)
  v.aller(place('depart')); assert.equal(la(), 3)
})

test('le dévoilement suit sa musique ; la remontée part du compte à rebours', () => {
  const { v, dans } = partir(), lu = () => v.lire('/api/soirees/-1/devoilement')
  v.aller(place('stop')); assert.equal(lu().pas, 0)
  v.aller(place('jury')); assert.equal(lu().pas, 1)
  v.aller(place('remontee')); dans(2)                                        // un ordinateur lent
  assert.equal(lu().pas, 26); assert.ok(lu().auto.ecoule_ms < 6000)
  v.aller(place('podium')); assert.equal(lu().pas, 27); assert.equal(lu().podium_ms, 12000)
  v.aller(place('notre-pays')); assert.equal(lu().pas, 27); assert.equal(lu().podium_ms, 0)
  assert.equal(lu().habillage.id, 'x'); assert.deepEqual(v.lire('/api/tele').habillage.pays, ['SE'])
})

test('les images sont dessinées ici ; le reste va au serveur', () => {
  const { v } = partir()
  for (const c of ['qr.svg', 'invites/2/portrait', 'photos/1']) assert.match(v.image(`/api/soirees/-1/${c}`), /^data:image\/svg/)
  assert.equal(v.image('/api/soirees/4/qr.svg'), '/api/soirees/4/qr.svg'); assert.equal(v.lire('/api/reglages'), undefined)
})

test('les vraies photos du tag, et des dessins pour qui n’en a pas', async () => {
  const v = creerVisite(donnees(), null, () => 0, Promise.resolve({ cartes: { 1: ['/api/ouverture/vignettes/a'] } }))
  const { cartes } = await v.lire('/api/soirees/-1/ouverture/cartes')
  assert.deepEqual(cartes[1], ['/api/ouverture/vignettes/a']); assert.equal(cartes[2].length, 4); assert.match(cartes[2][0], /^data:image/)
})
