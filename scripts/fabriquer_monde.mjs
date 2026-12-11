// Usage (une fois, hors du dépôt) : dans un dossier vide, `npm install world-atlas@2 topojson-client@3
// i18n-iso-countries@7 d3-geo@3`, puis `node <dépôt>/scripts/fabriquer_monde.mjs <dépôt>/frontend/src/lib/monde.json`.
// Fabrique frontend/src/lib/monde.json depuis world-atlas (Natural Earth 1:50m, domaine public) : contour simplifié
// et point de départ de chaque pays (code ISO à deux lettres).
import fs from 'node:fs'
import { feature } from 'topojson-client'
import { geoCentroid, geoArea } from 'd3-geo'
import pays from 'i18n-iso-countries'
const topo = JSON.parse(fs.readFileSync('node_modules/world-atlas/countries-50m.json'))
const fc = feature(topo, topo.objects.countries)
// points de départ choisis à la main (capitale) là où le centre du plus grand morceau tombe loin de la population
const CAPITALES = { RU: [37.62, 55.75], US: [-77.04, 38.9], CA: [-75.7, 45.42], AU: [151.21, -33.87], CN: [116.4, 39.9],
  NO: [10.75, 59.91], KZ: [71.43, 51.13], IN: [77.21, 28.61], BR: [-47.88, -15.79], GB: [-0.13, 51.5], SE: [18.07, 59.33],
  FI: [24.94, 60.17], IS: [-21.9, 64.15], GR: [23.73, 37.98], HR: [15.98, 45.81], IT: [12.5, 41.9], ES: [-3.7, 40.42],
  PT: [-9.14, 38.72], TR: [32.85, 39.93], AZ: [49.87, 40.41], GE: [44.79, 41.72], AM: [44.51, 40.18], IL: [34.78, 32.08],
  CY: [33.38, 35.17], MT: [14.51, 35.9], SM: [12.45, 43.94], MC: [7.42, 43.74], AD: [1.52, 42.51], LU: [6.13, 49.61],
  LI: [9.52, 47.14], VA: [12.45, 41.9], JP: [139.69, 35.69], KR: [126.98, 37.57], PH: [120.98, 14.6], ID: [106.85, -6.21],
  NZ: [174.78, -41.29], DK: [12.57, 55.68], NL: [4.9, 52.37], BE: [4.35, 50.85], IE: [-6.26, 53.35], CH: [7.45, 46.95],
  XK: [21.17, 42.66], MY: [101.69, 3.14], TH: [100.5, 13.76], VN: [105.85, 21.03], SG: [103.82, 1.35], MN: [106.92, 47.92],
  KG: [74.6, 42.87], UZ: [69.28, 41.31], TJ: [68.77, 38.56], TM: [58.38, 37.95], LA: [102.6, 17.97], KH: [104.92, 11.56],
  MM: [96.13, 19.75], BD: [90.41, 23.81], NP: [85.32, 27.72], BT: [89.64, 27.47], LK: [79.86, 6.93], PK: [73.05, 33.68],
  AF: [69.17, 34.53], IR: [51.39, 35.69], TW: [121.56, 25.03], HK: [114.17, 22.32], MO: [113.54, 22.2] }
const ARRONDI = 0.12
function simplifier(anneau) {
  // un contour qui passe la ligne de changement de date (Russie, Fidji…) : ses longitudes négatives passent à +360,
  // sinon il traverse toute la carte
  const lons = anneau.map((p) => p[0])
  if (Math.max(...lons) - Math.min(...lons) > 180) anneau = anneau.map(([x, y]) => [x < 0 ? x + 360 : x, y])
  const sortie = []
  let dernier = null
  for (const [x, y] of anneau) {
    const p = [Math.round(x * 20) / 20, Math.round(y * 20) / 20]
    if (dernier && Math.abs(p[0] - dernier[0]) < ARRONDI && Math.abs(p[1] - dernier[1]) < ARRONDI) continue
    sortie.push(p); dernier = p
  }
  return sortie.length >= 6 ? sortie : null
}
const sortie = {}
for (const f of fc.features) {
  let a2 = f.id ? pays.numericToAlpha2(f.id) : null
  if (!a2 && /kosovo/i.test(f.properties.name)) a2 = 'XK'
  if (!a2 && /n\. cyprus/i.test(f.properties.name)) continue
  if (!a2 || a2 === 'AQ') continue
  const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates
  let grand = null, aire = -1
  for (const p of polys) { const s = geoArea({ type: 'Polygon', coordinates: p }); if (s > aire) { aire = s; grand = p } }
  const c = CAPITALES[a2] || geoCentroid({ type: 'Polygon', coordinates: grand })
  const anneaux = []
  for (const p of polys) { const r = simplifier(p[0]); if (r) anneaux.push(r) }        // le contour extérieur seul
  if (sortie[a2] && sortie[a2].aire > aire) continue      // un même code pour deux entités (îlots) : on garde la plus grande
  sortie[a2] = { aire, c: [Math.round(c[0] * 100) / 100, Math.round(c[1] * 100) / 100], p: anneaux }
}
for (const [a2, c] of Object.entries(CAPITALES)) if (!sortie[a2]) sortie[a2] = { c, p: [] }   // micro-États absents
for (const v of Object.values(sortie)) delete v.aire
const texte = JSON.stringify({ _note: 'Natural Earth 1:50m (domaine public) via world-atlas, simplifié : contour extérieur de chaque morceau (p) et point de départ des faisceaux (c, capitale ou centre du plus grand morceau). Fabriqué par scripts/fabriquer_monde.mjs.', pays: sortie })
fs.writeFileSync(process.argv[2], texte)
console.log(Object.keys(sortie).length, 'pays', (texte.length / 1024).toFixed(0), 'Ko')
