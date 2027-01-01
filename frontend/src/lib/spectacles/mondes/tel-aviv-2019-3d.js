import { rvb, THREE, sin, floor, hypot, abs, cos, bruit, PI, R1, TAU, sqrt, R2, R3, R4 } from '../outils.js'
import { monde, V, X, poser, S, CAM, G, AU } from './formes.js'
const pie = ['#d8c6a0', '#a8794a', '#6b4a34', '#e9e0cc', '#7d8a86', '#b0543a'].map(rvb)
export const MONDE = monde({
  nom: 'La mosaïque retrouvée',
  pal: ['#0e0a06', '#3a2a1a', '#ffc983', '#6fd0c8'],
  brume: '#1d140b',
  densite: 0.015,
  env: 0.3,
  halo: 0.6,
  cleI: 1.3,
  cle: '#ffdca6',
  cleP: [-18, 9, 8],
  typo: { f: 'Marcellus SC', t: ['#fff2d6', '#e8c48c', '#a87a44'], an: 'machine', c3: '#bfeee8' },
  or: ['#e8d2a4', '#b0643c'],
  ciel: `float h=p.y;vec3 s=mix(vec3(.12,.075,.04),vec3(.012,.012,.03),smoothstep(-.05,.4,h));s+=vec3(.8,.85,1.)*etoiles(u*46.,.09)*smoothstep(.15,.5,h)*.6;return s;`,
  geo: () => {
    const g = new THREE.BoxGeometry(0.9, 0.9, 0.5, 2, 2, 1),
      p = g.attributes.position
    for (let i = 0; i < p.count; i++) {
      const f = 1 + 0.07 * sin(i * 7.7)
      p.setX(i, p.getX(i) * f)
      p.setY(i, p.getY(i) * (2 - f))
    }
    g.computeVertexNormals()
    return g
  },
  mat: { rough: 0.62, lueur: 0.07, env: 0.7 },
  voile: 0.5,
  N: 4800,
  serre: 1,
  serreT: 1.02,
  cadre: { f: (a) => 1, n: 72, c: '#c9b489', metal: 0, rough: 0.9, e: 0.17, p: 0.25 },
  sol: { c: '#7a5c38' },
  rig: [-12, 12].map((x, k) => ({ p: [x, 12, 6], r: [-0.3, -x * 0.06], bal: 0.06, l: 19, w: 3.6, i: 0.3, c: '#ffd9a0' })),
  vol: V.pousse(),
  retard: (i, a, b) => a[i] * 0.5 + b[i] * 0.5,
  eclat: X.souffle(4),
  // pavement : tresse et rosaces géométriques, à demi sous le sable
  repos: (i, t, o) => {
    const c = i % 96,
      r = floor(i / 96),
      x = (c - 47.5) * 0.34,
      z = -5 + r * 0.34
    const X1 = ((x + 60) % 4) - 2,
      Z1 = ((z + 60) % 4) - 2,
      d = hypot(X1, Z1),
      k = d < 0.5 ? 5 : d < 1 ? 3 : d < 1.35 ? 4 : d < 1.8 ? 1 : abs(sin(x * 3) + cos(z * 3)) > 1 ? 2 : 0
    const s = bruit(x * 0.25, z * 0.3) + t * 0.05
    poser(o, x, 0.02 + (s < -0.45 ? -0.4 : 0), z, 0.33, pie[k], 0.85)
    o.rx = -PI / 2
    o.rz = (R1[i] - 0.5) * 0.2
  },
  draps: [
    [S.pente({ i: 0.5 }), 7.6, 5.4, 0.97],
    [S.dome({ la: 0.9, lb: 0.6, r: 9, creux: true }), 7.6, 4.8, 0.97],
    [S.plat(), 7.6, 5, 0.97],
  ],
  chiffre: S.pente({ i: 0.35 }),
  mises: ['bas', 'droite', 'gauche'],
  style: CAM.plongee(23),
  place: (r, n) => {
    if (!r) return [0, 0.1, 1]
    const k = r < 9 ? 0 : 1,
      m = k ? 17 : 8,
      q = k ? r - 9 : r - 1,
      a = (q / m) * TAU - PI / 2 + (k ? 0.1 : 0)
    return [cos(a) * (k ? 14 : 7.4), 0.1, 1 + sin(a) * (k ? 7.8 : 4.2)]
  },
  tas: (j, o) => {
    const a = j * 2.39996,
      r = sqrt(j + 0.3) * 0.2
    o.x += cos(a) * r
    o.z += sin(a) * r
    o.y += 0.1
    o.rx = -PI / 2
    o.rz = a
  },
  unite: 0.33,
  etiq: [0, 0, 1.55],
  ancres: { 8: [0, 0.5, 1.6], 12: [0, 4, 0] },
  cam: {
    8: [
      [0, 0.98, 23, 0.06, 0, 0],
      [0, 0.95, 22.5, 0.06, 0, 0],
    ],
    12: [0.1, 0.5, 20, 0.2, 0, 0],
  },
  hTop: 38,
  pTop: 42,
  vide8: 1,
  chemin: (p) => {
    const a = PI * (1.02 - p * 1.04)
    return [cos(a) * 8 + 0.6, 1.4 + sin(a) * 9, 1 - p * 2]
  },
  base: [0, 6, 0],
  groupe: G.cercle(4, 6.4, 1.25),
  autour: AU.anneau(0.36, 0.75, { r: 4.9, e: 2.4, v: 0.08 }),
  entree: (p) => ({ y: -(1 - p) * 6 }),
  decor(K) {
    const pi = K.m('#b79a6c', { rough: 0.95 }),
      bo = K.m('#5a3d22', { rough: 0.9 }),
      sa = K.m('#9a7446', { rough: 1 })
    for (const [w, d, x, z] of [
      [46, 3, 0, -13],
      [3, 30, -21.5, 0],
      [3, 30, 21.5, 0],
    ])
      for (let k = 0; k < 4; k++) K.mets(K.cube(w - (w > 10 ? 0 : k * 0.5), 1.1, d - (d > 10 ? 0 : k * 0.5)), sa, x + (w > 10 ? 0 : Math.sign(x) * k * 0.8), 0.5 + k * 1.1, z - (w > 10 ? k * 0.8 : 0))
    const col = (x, z, h) => {
      const g = K.grp(x, 0, z)
      K.mets(
        K.tour(
          [
            [1.1, 0],
            [1.1, 0.4],
            [0.85, 0.8],
            [0.8, h],
          ],
          20,
        ),
        pi,
        0,
        0,
        0,
        [0, 0, 0],
        1,
        g,
      )
      K.semis(K.cyl(0.1, 0.1, h - 0.8, 6), pi, 16, (i) => [cos((i / 16) * TAU) * 0.82, h / 2 + 0.4, sin((i / 16) * TAU) * 0.82], g)
      return g
    }
    col(-14, -8, 8.4)
    col(-7, -9, 11)
    col(7, -9, 6)
    col(14, -8, 9.6)
    K.mets(K.cube(9, 1.2, 1.8), pi, -10.5, 11, -8.6, [0, 0.1, -0.32])
    K.mets(K.cyl(0.85, 0.85, 6, 20), pi, 15, 0.85, 2, [PI / 2, 0, 0.5])
    for (const x of [-17, 17]) {
      const g = K.grp(x, 0, 4)
      for (let k = 0; k < 3; k++) K.mets(K.cyl(0.08, 0.08, 7, 6), bo, cos(k * 2.1) * 0.9, 3.4, sin(k * 2.1) * 0.9, [sin(k * 2.1) * -0.25, 0, cos(k * 2.1) * 0.25], 1, g)
      K.mets(K.cyl(0.5, 0.9, 1.2, 16), K.m('#ddd', { metal: 0.9, rough: 0.3 }), 0, 7, 0, [0, 0, x > 0 ? 1 : -1], 1, g)
      K.halo('#ffd9a0', -Math.sign(x) * 0.8, 6.8, 0, 6, 0.9, g)
    }
    K.semis(K.cyl(0.05, 0.05, 1.2, 5), K.m('#e8e0d0'), 30, (i) => [((i % 15) - 7) * 2.4, 0.6, i < 15 ? -6 : 9.6])
    const cor = K.semis(K.cube(2.4, 0.03, 0.03), K.lum('#ffffff', 0.7), 28, (i) => [((i % 14) - 6.5) * 2.4, 1.1, i < 14 ? -6 : 9.6])
    const sb = K.semis(K.boule(0.045, 5), K.lum('#ffd9a0', 0.9), 420, (i) => [0, 0, 0])
    return (t, m, E) => {
      sb.poser((i) => [((R1[i] * 44 + t * (2 + R2[i] * 5) * (0.4 + E.e)) % 44) - 22, 0.2 + R3[i] * R3[i] * 9 + sin(t + i) * 0.3, (R4[i] - 0.5) * 24])
    }
  },
})
