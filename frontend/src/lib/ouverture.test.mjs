// Tests de lib/ouverture.js : node --test frontend/src/lib/ouverture.test.mjs
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { ETAPES, suivante, premiere, cadre, projeter, interpoler, surArc, rvb, bandes, calendrierFaisceaux, dureeZoom,
  zoomDuLieu, arrivee, faisceaux, invitesDu, initiale, vuesAPrechauffer, capDuLieu, PLONGEE } from './ouverture.js'

const MONDE = { pays: { FR: { c: [2.46, 46.57] }, SE: { c: [18.07, 59.33] }, IT: { c: [12.5, 41.9] }, AU: { c: [151.21, -33.87] } } }

test('étapes : ordre, suivante, première', () => {
  assert.deepEqual(ETAPES, ['generique', 'carte', 'zooms', 'convergence', 'douze', 'fini'])
  assert.equal(suivante('generique'), 'carte')
  assert.equal(suivante('douze'), 'fini')
  assert.equal(suivante('fini'), 'fini')
  assert.equal(suivante('nimporte'), 'fini')
  assert.equal(premiere({ generique: { present: true } }), 'generique')
  assert.equal(premiere({ generique: { present: false } }), 'carte')
})

test('cadre : tous les points à l\'écran, au rapport 16/9', () => {
  const pts = [[2.46, 46.57], [18.07, 59.33], [12.5, 41.9], [-9.1, 38.7]]
  const c = cadre(pts)
  for (const [lon, lat] of pts) {
    const [x, y] = projeter(c, lon, lat, 1920, 1080)
    assert.ok(x > 0 && x < 1920 && y > 0 && y < 1080, `${lon},${lat} → ${x},${y}`)
  }
  // l'Australie élargit le cadre
  assert.ok(cadre([...pts, [151.21, -33.87]]).W > c.W * 3)
  // un seul point : une largeur minimale
  assert.ok(cadre([[2, 46]]).W >= 4)
  // aucun point : un cadre par défaut
  assert.ok(cadre([]).W > 0)
})

test('interpoler : les bouts et une largeur en échelle logarithmique', () => {
  const a = { lat0: 46, u0: 0, v0: 46, W: 100 }, b = { lat0: 44, u0: 1, v0: 44, W: 1 }
  assert.deepEqual(interpoler(a, b, 0), a)
  assert.deepEqual(interpoler(a, b, 1), b)
  assert.ok(Math.abs(interpoler(a, b, 0.5).W - 10) < 1e-9)
})

test('arc : part de a, arrive en b, bombé vers le haut', () => {
  const a = [100, 500], b = [900, 500]
  assert.deepEqual(surArc(a, b, 0), a)
  assert.deepEqual(surArc(a, b, 1), b)
  assert.ok(surArc(a, b, 0.5)[1] < 500)
  assert.ok(surArc(b, a, 0.5)[1] < 500)
})

test('couleurs et bandes', () => {
  assert.equal(rvb([0, 85, 164]), 'rgb(0, 85, 164)')
  assert.equal(rvb([20, 20, 20]), 'rgb(70, 70, 70)')
  assert.deepEqual(bandes(1, 4), [0])
  assert.deepEqual(bandes(3, 4), [-4, 0, 4])
})

test('calendrier des faisceaux : étalé, borné', () => {
  const c = calendrierFaisceaux(25)
  assert.equal(c.departs.length, 25)
  assert.ok(c.departs[24] - c.departs[0] <= 3200 + 1e-9)
  assert.ok(c.fin > c.arrivee)
  assert.equal(calendrierFaisceaux(1).departs[0], 800)
  assert.ok(calendrierFaisceaux(0).fin > 0)
})

test('durée des zooms : 60 s au plus, 2 à 5 s chacun', () => {
  assert.equal(dureeZoom(0), 0)
  assert.equal(dureeZoom(3), 5000)
  assert.equal(dureeZoom(20), 3000)
  assert.equal(dureeZoom(60), 2000)
  assert.equal(zoomDuLieu({ precision: 'maison' }).zoom > zoomDuLieu({ precision: 'ville' }).zoom, true)
})

test('arrivée : chez Julien, sinon notre pays, sinon Paris', () => {
  assert.deepEqual(arrivee({ chez_moi: { lat: 44.1, lon: 0.6 } }, MONDE), [0.6, 44.1])
  assert.deepEqual(arrivee({ chez_moi: null, notre_pays: 'FR' }, MONDE), [2.46, 46.57])
  assert.deepEqual(arrivee({ chez_moi: null, notre_pays: 'ZZ' }, MONDE), [2.35, 48.86])
})

test('faisceaux : un par pays connu, pas de notre pays vers lui-même, couleurs gardées', () => {
  const d = { notre_pays: 'FR', pays: [{ code: 'SE', couleurs: [[0, 106, 167], [254, 204, 0]] }, { code: 'FR', couleurs: [] },
    { code: 'ZZ', couleurs: [] }, { code: 'AU', couleurs: [] }] }
  const f = faisceaux(d, MONDE)
  assert.deepEqual(f.map((x) => x.code), ['SE', 'AU'])
  assert.deepEqual(f[0].couleurs, [[0, 106, 167], [254, 204, 0]])
  assert.equal(f[1].couleurs.length, 1)                    // repli : la couleur de l'appli
  assert.deepEqual(f[0].vers, [2.46, 46.57])
  assert.deepEqual(faisceaux({ ...d, notre_pays: 'ZZ' }, MONDE), [])
})

test('invités d\'un groupe, initiale', () => {
  const d = { invites: [{ id: 1, prenom: 'Ana' }, { id: 2, prenom: 'Bob' }] }
  assert.deepEqual(invitesDu({ invites: [2, 9, 1] }, d).map((g) => g.prenom), ['Bob', 'Ana'])
  assert.equal(initiale('élodie'), 'É')
  assert.equal(initiale(''), '?')
})

test('préchauffage (1.21.1) : trois vues par lieu, la dernière est celle d\'arrivée ; chez nous jusqu\'au bout de la plongée', () => {
  const gr = [{ lieu: { lat: 48.1, lon: -1.7, precision: 'maison' } }, { lieu: { lat: 43.3, lon: 5.4, precision: 'ville' } }]
  const v = vuesAPrechauffer(gr, [0.6, 44.2])
  assert.equal(v.length, 9)
  assert.deepEqual(v[2], { center: [-1.7, 48.1], zoom: zoomDuLieu(gr[0].lieu).zoom, pitch: zoomDuLieu(gr[0].lieu).pitch, bearing: capDuLieu(0) })
  assert.equal(v[5].bearing, capDuLieu(1))
  assert.deepEqual(v.at(-1), { center: [0.6, 44.2], ...PLONGEE })
  assert.ok(v.every((x) => x.zoom >= 8.5))
  assert.equal(vuesAPrechauffer([], null).length, 0)
  assert.notEqual(capDuLieu(0), capDuLieu(1))
})

import { mercator, inverse, vol, planFilm, cameraA, repereSuivant, etapeDuFilm, FONDU_ENTREE } from './ouverture.js'

test('film (1.22) : mercator et son inverse', () => {
  for (const p of [[0.6, 44.2], [-1.7, 48.1], [151.2, -33.9]]) {
    const q = inverse(mercator(p, 7), 7)
    assert.ok(Math.abs(q[0] - p[0]) < 1e-9 && Math.abs(q[1] - p[1]) < 1e-9)
  }
})

test('film (1.22) : le vol part de a, arrive en b, recule au milieu sur une longue distance', () => {
  const a = { center: [2.35, 48.86], zoom: 15, pitch: 0, bearing: 0 }, b = { center: [5.37, 43.3], zoom: 15, pitch: 50, bearing: 20 }
  assert.deepEqual(vol(a, b, 0), a)
  assert.deepEqual(vol(a, b, 1), b)
  const m = vol(a, b, 0.5)
  assert.ok(m.zoom < 12, `le vol prend de la hauteur : ${m.zoom}`)
  assert.ok(Math.abs(m.pitch - 25) < 1e-9 && Math.abs(m.bearing - 10) < 1e-9)
  // sur place : seul le zoom change
  const z = vol({ ...a }, { ...a, zoom: 18 }, 0.5)
  assert.ok(Math.abs(z.center[0] - 2.35) < 1e-9 && z.zoom > 15 && z.zoom < 18)
  // le cap passe par le plus court chemin
  assert.ok(Math.abs(vol({ ...a, bearing: 170 }, { ...a, bearing: -170 }, 0.5).bearing - 180) < 1e-9)
})

test('film (1.22) : le plan', () => {
  const gr = [{ lieu: { lat: 48.1, lon: -1.7, precision: 'maison' } }, { lieu: { lat: 43.3, lon: 5.4, precision: 'ville' } }]
  const cc = { center: [1, 46], zoom: 5.5 }
  const p = planFilm(gr, [0.6, 44.2], 8000, cc)
  assert.equal(p.apparitions.length, 2)
  assert.equal(p.mouvements[0].debut, 8000 + FONDU_ENTREE)
  assert.ok(p.apparitions[0] < p.apparitions[1] && p.apparitions[1] < p.convergence)
  assert.ok(p.convergence < p.volPhotos.debut && p.volPhotos.fin === p.arrivee && p.arrivee < p.plongee)
  assert.equal(p.duree, p.fondu.fin)
  assert.deepEqual(p.reperes, { zooms: 8, convergence: p.convergence / 1000, plongee: p.plongee / 1000 })
  // caméra : départ sur la France pendant le fondu d'entrée, chez le premier invité à son apparition, chez nous à la fin
  assert.equal(cameraA(p, 8100).zoom, 5.2)
  const c1 = cameraA(p, p.apparitions[0])
  assert.ok(Math.abs(c1.center[0] + 1.7) < 1e-6 && Math.abs(c1.zoom - zoomDuLieu(gr[0].lieu).zoom) < 1e-6)
  const fin = cameraA(p, p.duree)
  assert.deepEqual(fin.center, [0.6, 44.2])
  assert.equal(fin.zoom, PLONGEE.zoom)
  // sans lieu : convergence dès le début de la carte
  const vide = planFilm([], [0.6, 44.2], 5000, cc)
  assert.equal(vide.convergence, 5000 + FONDU_ENTREE)
})

test('film (1.22) : repères et étapes', () => {
  const r = { zooms: 8, convergence: 30, plongee: 36 }
  assert.equal(repereSuivant(r, 2), 8)
  assert.equal(repereSuivant(r, 8), 30)
  assert.equal(repereSuivant(r, 36.5), null)
  assert.equal(etapeDuFilm(r, 3), 'carte')
  assert.equal(etapeDuFilm(r, 9), 'zooms')
  assert.equal(etapeDuFilm(r, 31), 'convergence')
})
