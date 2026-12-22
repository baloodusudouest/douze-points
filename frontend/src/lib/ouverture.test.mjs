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
  assert.equal(rvb([20, 20, 20]), 'rgb(105, 105, 105)')   // 1.24.2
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

test('arrivée : chez le propriétaire, sinon notre pays, sinon Paris', () => {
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

import { mercator, inverse, vol, planFilm, cameraA, repereSuivant, etapeDuFilm, FONDU_FRANCE, VUE_FRANCE, cameraFrance,
  allumagePoints, eclatPoint, cadre as cadreDe, projeter as projeterDans } from './ouverture.js'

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
  assert.equal(p.mouvements[0].debut, 8000 + FONDU_FRANCE + VUE_FRANCE)   // 1.24 : fondu, puis la vue de la France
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
  assert.equal(vide.convergence, 5000 + FONDU_FRANCE)                      // sans lieu : pas de vue de la France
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

test('1.24 : la vue de la France — caméra au cadre des faisceaux, points allumés un à un', () => {
  // la caméra MapLibre montre le même cadre : un point du cadre tombe au même pixel (Mercator, tuiles de 512 px)
  const c = cadreDe([[0.6, 44.2], [-1.7, 48.1], [5.4, 43.3]], { largeurMin: 9, marge: 0.2 })
  const L = 1920, H = 1080
  const cam = cameraFrance(c, L)
  for (const pt of [[-1.7, 48.1], [5.4, 43.3], [0.6, 44.2]]) {
    const a = projeterDans(c, pt[0], pt[1], L, H)
    const m0 = mercator(cam.center, cam.zoom), m1 = mercator(pt, cam.zoom)
    const b = [L / 2 + m1[0] - m0[0], H / 2 + m1[1] - m0[1]]
    assert.ok(Math.abs(a[0] - b[0]) < 1 && Math.abs(a[1] - b[1]) < 40, `${pt} : ${a} / ${b}`)   // vertical : à l'échelle de la France
  }
  assert.equal(cam.pitch, 0)
  // allumage : dans les 60 % de la vue, 450 ms d'écart au plus
  const q = allumagePoints(3, { debut: 1000 })
  assert.deepEqual(q, [1250, 1700, 2150])
  const beaucoup = allumagePoints(20)
  assert.ok(beaucoup.at(-1) <= 250 + VUE_FRANCE * 0.6 + 1)
  assert.deepEqual(allumagePoints(0), [])
  // éclat : 0 avant, 1 allumé, s'éteint après la fin de la vue
  assert.equal(eclatPoint(900, 1000, 4000), 0)
  assert.equal(eclatPoint(2000, 1000, 4000), 1)
  assert.equal(eclatPoint(4700, 1000, 4000), 0)
  // le film garde la vue de la France : la caméra y est immobile, sur le cadre des faisceaux
  const gr = [{ lieu: { lat: 48.1, lon: -1.7, precision: 'maison' } }]
  const p = planFilm(gr, [0.6, 44.2], 8000, { center: [1, 46], zoom: 5.5 }, cam)
  assert.deepEqual(cameraA(p, 8000 + FONDU_FRANCE + 1500), cam)
  assert.equal(p.france.points.length, 1)
  assert.equal(p.france.fin, 8000 + FONDU_FRANCE + VUE_FRANCE)
})

test('1.25 : le tour à 360° — couronne, caméra, plan du film', async () => {
  const { couronne, cameraTour, echelleDrapeau, eclatDrapeaux, TOUR, APPROCHE_TOUR, ZOOM_TOUR, PITCH_TOUR } = await import('./ouverture.js')
  const maison = [0.6, 44.15]
  const c = couronne(maison, 4, 1920)
  assert.equal(c.length, 4)
  // tous à la même distance de la maison (≈ 21 % de 1920 px au zoom du tour)
  const m = mercator(maison, ZOOM_TOUR)
  const d = c.map((p) => { const q = mercator(p, ZOOM_TOUR); return Math.hypot(q[0] - m[0], q[1] - m[1]) })
  for (const x of d) assert.ok(Math.abs(x - 0.21 * 1920) < 4, `rayon ${x}`)
  assert.ok(c[0][1] > maison[1])                                     // le premier au nord
  assert.deepEqual(couronne(maison, 0, 1920), [])
  assert.deepEqual(cameraTour(maison, 30), { center: maison, zoom: ZOOM_TOUR, pitch: PITCH_TOUR, bearing: 30 })
  assert.ok(echelleDrapeau(1000, 1080) > echelleDrapeau(200, 1080))   // plus grand devant
  assert.equal(eclatDrapeaux(0, 100, 900), 0)
  assert.equal(eclatDrapeaux(800, 100, 900), 1)
  assert.equal(eclatDrapeaux(1500, 100, 900), 0)
  // le film : approche, tour complet (cap 0 → 360 → 0), plongée après le tour ; sans pays, comme avant
  const gr = [{ lieu: { lat: 48.1, lon: -1.7, precision: 'maison' } }]
  const sans = planFilm(gr, maison, 8000, { center: [1, 46], zoom: 5.5 }, null, 0)
  const avec = planFilm(gr, maison, 8000, { center: [1, 46], zoom: 5.5 }, null, 25)
  assert.equal(sans.tour, null)
  assert.equal(avec.plongee - sans.plongee, 600 + APPROCHE_TOUR + TOUR + 200 - 900)
  const t0 = avec.tour.debut
  assert.equal(cameraA(avec, t0 + 1).pitch, PITCH_TOUR)
  assert.ok(Math.abs(cameraA(avec, t0 + TOUR / 2).bearing - 180) < 1)
  assert.equal(cameraA(avec, avec.tour.fin + 50).bearing, 0)
  assert.ok(avec.reperes.tour > avec.reperes.convergence && avec.reperes.tour < avec.reperes.plongee)
  assert.equal(repereSuivant(avec.reperes, avec.reperes.convergence + 1), avec.reperes.tour)
})

test('1.26 : une minute pile — les zooms se partagent le temps, le reste va au tour', async () => {
  const o = await import('./ouverture.js')
  for (const n of [1, 2, 4, 6, 9, 12]) {
    const m = o.minutage({ nLieux: n, faisceauxMs: 8700 })
    assert.equal(m.total, o.MINUTE, `n=${n}`)
    assert.ok(m.zoom >= o.ZOOM_MIN && m.zoom <= o.ZOOM_MAX)
    const gr = Array.from({ length: n }, (_, i) => ({ lieu: { lat: 44 + i / 10, lon: 0.5, precision: 'maison' } }))
    const p = o.planFilm(gr, [0.6, 44.15], 8700, { center: [1, 46], zoom: 5 }, null, 25, m)
    assert.equal(p.duree + o.ENTREE_DOUZE, o.MINUTE, `film n=${n}`)
    // le tour garde la même vitesse : un tour complet par 8 s environ
    const fin = p.mouvements.find((x) => x.tour)
    assert.equal(fin.tours, o.toursDe(m.tour))
    assert.ok(Math.abs(o.cameraA(p, fin.fin - 1).bearing - 360 * fin.tours) < 1)
  }
  // beaucoup de lieux : zooms au plus court, tour raccourci, la minute peut déborder
  const trop = o.minutage({ nLieux: 30, faisceauxMs: 8700 })
  assert.equal(trop.zoom, o.ZOOM_MIN)
  assert.equal(trop.tour, o.TOUR_MIN)
  assert.ok(trop.total > o.MINUTE)
  // sans tour (carte embarquée) : les zooms prennent tout
  const plats = o.minutage({ nLieux: 4, faisceauxMs: 8700, tour: false })
  assert.equal(plats.tour, 0)
  assert.ok(plats.zoom > o.minutage({ nLieux: 4, faisceauxMs: 8700 }).zoom)
  assert.equal(o.toursDe(8000), 1)
  assert.equal(o.toursDe(28500), 4)
})

test('1.26 : style satellite — photos IGN sur la France, Sentinel-2 dessous, noms des villes en blanc', async () => {
  const { styleSatellite, bornesDuCadre, BORNES_FRANCE, CREDIT_IGN, CREDIT_EOX } = await import('./satellite.js')
  const base = { glyphs: 'https://g/{fontstack}/{range}.pbf', sprite: 'https://s/sprite', sources: { openmaptiles: { type: 'vector', url: 'https://t' }, autre: {} },
    layers: [{ id: 'water', type: 'fill', source: 'openmaptiles', 'source-layer': 'water' },
             { id: 'label_city', type: 'symbol', source: 'openmaptiles', 'source-layer': 'place', paint: { 'text-color': '#333' } },
             { id: 'label_country_1', type: 'symbol', source: 'openmaptiles', 'source-layer': 'place' }] }
  const st = await styleSatellite(base, { france: 'https://ign/{z}/{x}/{y}', monde: 'https://eox/{z}/{y}/{x}' })
  assert.deepEqual(st.layers.map((l) => l.id), ['fond', 'monde', 'france', 'label_city'])
  assert.equal(st.layers[3].paint['text-color'], '#ffffff')
  assert.deepEqual(st.sources.france.bounds, BORNES_FRANCE)
  assert.equal(st.sources.france.attribution, CREDIT_IGN)
  assert.equal(st.sources.monde.attribution, CREDIT_EOX)
  assert.ok(st.sources.openmaptiles && !st.sources.autre)
  assert.equal(st.glyphs, base.glyphs)
  // style de base injoignable : les photos seules, sans police
  const seul = await styleSatellite({}, { france: 'f', monde: 'm' })
  assert.deepEqual(seul.layers.map((l) => l.id), ['fond', 'monde', 'france'])
  assert.equal(seul.glyphs, undefined)
  // bornes d'un cadre : autour du centre, dans les limites du monde
  const b = bornesDuCadre({ lat0: 46, u0: 2 * Math.cos(46 * Math.PI / 180), v0: 46, W: 10 }, 1920, 1080, 0)
  assert.ok(Math.abs((b[0] + b[2]) / 2 - 2) < 1e-6 && Math.abs((b[1] + b[3]) / 2 - 46) < 1e-6)
})

// ---------------------------------------------------------------- 1.27 : la Terre la nuit, une minute pile
import * as nuit from './ouverture.js'

test('1.27 : le déroulé dure une minute pile, avec ou sans zooms, avec ou sans carte en ligne', () => {
  for (const zooms of [false, true]) for (const enLigne of [true, false]) for (const n of [0, 1, 5, 12]) {
    const d = nuit.deroule({ nPays: 25, nLieux: n, zooms, enLigne })
    assert.equal(d.duree, 60000, `zooms=${zooms} enLigne=${enLigne} n=${n}`)
    assert.ok(d.parPays >= nuit.NUIT.parPaysMin)
    assert.equal(d.melange.fin, 60000)
    if (!enLigne) { assert.equal(d.zooms.fin - d.zooms.debut, 0); assert.equal(d.tour.fin - d.tour.debut, 0) }
  }
  const z = nuit.deroule({ nPays: 25, nLieux: 4, zooms: true })
  assert.equal(z.parZoom, 3500)
  assert.equal(z.zooms.fin - z.zooms.debut, 14000)
  // beaucoup de lieux : les zooms raccourcissent pour laisser aux pays leur temps minimum
  const beaucoup = nuit.deroule({ nPays: 25, nLieux: 9, zooms: true })
  assert.ok(beaucoup.parZoom < 3500 && beaucoup.parZoom >= 1500)
  assert.ok(beaucoup.parPays >= nuit.NUIT.parPaysMin - 1e-9)
})

test('1.27 : les pays du plus lointain au plus proche, sans le nôtre', () => {
  const monde = { pays: { FR: { c: [2.5, 46.5] }, AU: { c: [134, -25] }, ES: { c: [-3.7, 40.2] }, SE: { c: [16, 62] }, IL: { c: [35, 31.5] } } }
  const donnees = { notre_pays: 'FR', pays: ['ES', 'AU', 'FR', 'SE', 'IL', 'XX'].map((code) => ({ code, nom: code, artiste: 'A' })) }
  const o = nuit.paysDuPlusLoin(donnees, monde).map((p) => p.code)
  assert.deepEqual(o, ['AU', 'IL', 'SE', 'ES'])
})

test('1.27 : le globe finit exactement sur la vue de la France de la carte en ligne', () => {
  const camFrance = { center: [1.2, 45.5], zoom: 6.1, pitch: 0, bearing: 0 }
  const d = nuit.deroule({ nPays: 3, nLieux: 2 })
  const c = nuit.cameraGlobe(d, d.zoomFrance.fin, { ordre: [[134, -25], [35, 31], [16, 62]], notre: [2.5, 46.5], camFrance, H: 1080 })
  assert.ok(Math.abs(c.l0 - 1.2) < 1e-9 && Math.abs(c.p0 - 45.5) < 1e-9)
  assert.ok(Math.abs(c.R - nuit.rayonDeCamera(camFrance)) < 1e-6)
  // au début : le plus lointain au centre
  const debut = nuit.cameraGlobe(d, 0, { ordre: [[134, -25]], notre: [2.5, 46.5], camFrance, H: 1080 })
  assert.equal(debut.l0, 134)
  // l'échelle du globe au centre est celle de MapLibre : 1° de latitude a la même taille en pixels
  const R = nuit.rayonDeCamera(camFrance)
  const a = nuit.ortho(1.2, 45.5, 1.2, 45.5, R, 0, 0), b = nuit.ortho(1.2, 45.6, 1.2, 45.5, R, 0, 0)
  const ya = nuit.mercator([1.2, 45.5], camFrance.zoom)[1], yb = nuit.mercator([1.2, 45.6], camFrance.zoom)[1]
  assert.ok(Math.abs(Math.abs(b[1] - a[1]) - Math.abs(yb - ya)) / Math.abs(yb - ya) < 0.01)
})

test('1.27 : le plan du film suit le déroulé (zooms, maisons, tour, 12)', () => {
  const gr = [{ lieu: { lon: 0.62, lat: 44.2, precision: 'maison' } }, { lieu: { lon: 1.4, lat: 43.6, precision: 'ville' } }]
  const camFrance = { center: [1, 46], zoom: 5.5 }, camMaisons = { center: [0.9, 44], zoom: 8 }
  const d = nuit.deroule({ nPays: 20, nLieux: 2, zooms: true })
  const p = nuit.planNuit(d, gr, [0.6, 44.15], camFrance, camMaisons, { zooms: true })
  assert.equal(p.duree, 60000)
  assert.equal(p.apparitions.length, 2)
  assert.ok(p.apparitions[0] > d.zooms.debut && p.apparitions[1] < d.zooms.fin)
  assert.equal(p.reperes.convergence, d.maisons.debut / 1000)
  assert.equal(p.reperes.plongee, d.melange.debut / 1000)
  // pendant le tour, la caméra tourne autour de la maison
  const c1 = nuit.cameraA(p, d.tour.debut + 2000, { largeur: 1920, hauteur: 1080 })
  const c2 = nuit.cameraA(p, d.tour.fin, { largeur: 1920, hauteur: 1080 })
  assert.equal(c1.pitch, nuit.PITCH_TOUR)
  assert.notEqual(c1.bearing, c2.bearing)
  // sans zooms : les visages apparaissent à la vue des maisons
  const d2 = nuit.deroule({ nPays: 20, nLieux: 2 })
  const p2 = nuit.planNuit(d2, gr, [0.6, 44.15], camFrance, camMaisons)
  assert.ok(p2.apparitions.every((t) => t >= d2.maisons.debut && t < d2.faisceaux.debut))
  // le cercle des visages est à l'intérieur de la couronne des drapeaux
  const m = [0.6, 44.15]
  const dist = ([lon, lat]) => Math.hypot((lon - m[0]) * Math.cos(m[1] * Math.PI / 180), lat - m[1])
  assert.ok(dist(nuit.cercleVisages(m, 6, 1920)[0]) < dist(nuit.couronne(m, 25, 1920)[0]))
})
