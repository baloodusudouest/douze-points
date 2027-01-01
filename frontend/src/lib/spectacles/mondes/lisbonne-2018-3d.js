import { rvb, floor, hypot, cos, abs, THREE, max, sin, cl, TAU, PI, pow } from '../outils.js'
import { monde, V, poser, CAM, G } from './formes.js'
const NC = 92
const NL = 52
const CA = 0.305
const bl = ['#f4f1e6', '#1d4fa3', '#0f2f73', '#6f9bd8', '#e8b52a'].map(rvb)
const caseMur = (i) => [((i % NC) - (NC - 1) / 2) * CA, 14.2 - floor(i / NC) * CA]
const mosaique = (x, y) => {
  const X1 = (((x + 40) % 3.05) / 3.05) * 2 - 1,
    Y1 = (((y + 40) % 3.05) / 3.05) * 2 - 1,
    a = Math.atan2(Y1, X1),
    d = hypot(X1, Y1),
    p = 0.55 + 0.3 * cos(a * 4)
  return d < 0.16 ? 4 : d < p * 0.55 ? 1 : d < p ? 3 : d < p + 0.14 ? 2 : abs(X1) + abs(Y1) > 1.55 ? 1 : 0
}
export const MONDE = monde({
  nom: 'Le mur d’azulejos',
  pal: ['#060d1f', '#143a7a', '#9fd0ff', '#ffcf4a'],
  brume: '#0a1630',
  densite: 8e-3,
  env: 0.8,
  halo: 0.4,
  cleI: 1.4,
  cle: '#fff4e0',
  cleP: [-12, 14, 16],
  typo: { f: 'Yeseva One', g: 400, t: ['#ffffff', '#ffffff', '#cfe4ff'], an: 'volets', trait: '#0b2358', te: 0.09, c3: '#ffe08a' },
  or: ['#ffcf4a', '#ffffff'],
  ciel: `return vec3(.01,.025,.06);`,
  geo: () =>
    new THREE.ExtrudeGeometry(
      (() => {
        const s = new THREE.Shape(),
          a = 0.44
        s.moveTo(-a, -a)
        s.lineTo(a, -a)
        s.lineTo(a, a)
        s.lineTo(-a, a)
        return s
      })(),
      { depth: 0.06, bevelEnabled: true, bevelSize: 0.05, bevelThickness: 0.05, bevelSegments: 2 },
    ),
  mat: { rough: 0.12, lueur: 0.1, env: 1.2, vernis: 1 },
  sombre: 0.58,
  N: NC * NL,
  serre: 1,
  taille: 1,
  cadre: { f: (a) => (1 / max(abs(cos(a)), abs(sin(a)))) * 0.86, n: 200, c: '#1d4fa3', metal: 0, rough: 0.12, e: 0.16, p: 0.2 },
  sol: { miroir: 0.7, c: '#0a1222', motif: 'float c=mod(floor(m.x*.5)+floor(m.z*.5),2.);b=mix(vec3(.008,.012,.022),vec3(.07,.08,.10),c);' },
  rig: [-11, 0, 11].map((x) => ({ p: [x, 18, 7], r: [-0.45, -x * 0.015], bal: 0.16, l: 20, w: 4, i: 0.22, c: '#bfe0ff' })),
  vol: V.bascule('ry', 1),
  retard: (i, a, b) => cl(((i % NC) / NC) * 0.8 + (floor(i / NC) / NL) * 0.2),
  eclat: (i, q, o, A) => {
    const d = hypot(o.x - A[0], o.y - A[1]),
      k = cl((q * 11 - d) / 2.2)
    if (k > 0 && k < 1) {
      o.ry += k * TAU
      o.z += sin(k * PI) * 1.2
    }
  },
  repos: (i, t, o) => {
    const [x, y] = caseMur(i),
      k = mosaique(x + 1.5, y),
      v = pow(max(0, sin(x * 0.35 + y * 0.25 - t * 1.1)), 24)
    poser(o, x, y, -4 + v * 0.4, CA * 1.02, bl[k], 0.8 + v * 0.7)
    o.ry = v * 0.8
  },
  draps: null,
  chiffre: null,
  mises: ['gauche', 'bas', 'droite'],
  style: CAM.frontal(21),
  place: (r, n) => [(r - (n - 1) / 2) * 1.07, 1.7, -3.8],
  tas: (j, o) => {
    o.x += ((j % 3) - 1) * CA
    o.y += floor(j / 3) * CA * 1
  },
  unite: CA * 1.03,
  etiq: [0, -0.45, 0.4],
  arrive: [0, 0, 5],
  ancres: { 8: [0, 6.6, 0] },
  cam: {
    8: [
      [0, 0.02, 20.5, 0.12, 0, 0],
      [0, 0.02, 20.5, 0.12, 0, 0],
    ],
  },
  hTop: 32,
  pTop: 40,
  vj: 0.05,
  chemin: (p) => [-6 + p * 14, 2.4 + p * 9.4, -3],
  base: [0, 6.4, 0],
  suivre: 0.4,
  rival: (c) => [c[0], c[1], -3.3],
  groupe: G.rangs(5, 3.9, 4.2, 8.6, 1.5),
  autour: null,
  entree: (p) => ({ ry: (1 - p) * PI }),
  decor(K) {
    const p = K.m('#d8d2c2', { rough: 0.8 })
    for (const c of [-1, 1]) {
      K.mets(K.cube(2.4, 18, 3), p, c * 15.6, 9, -4)
      K.mets(K.cube(2.9, 1, 3.5), p, c * 15.6, 0.5, -4)
    }
    K.mets(K.cube(35, 1.8, 3.4), p, 0, 15.6, -4)
    K.mets(K.cube(35, 0.5, 4), p, 0, 16.7, -4)
    K.mets(K.cube(30, 16, 0.3), K.m('#cfc8b8', { rough: 1 }), 0, 7, -4.6)
    return () => {}
  },
})
{
  const fixe = (u, v, w, h, t, q) => {
    q.x = u * w
    q.y = v * h
    q.z = 0
    const k = pow(max(0, sin(u * 2.4 + v - t * 1.3)), 22)
    q.z += k * 0.35
    q.ry = k * 0.7
  }
  MONDE.draps = [
    [fixe, 7.8, 5, 0.97],
    [fixe, 7.8, 5, 0.97],
    [fixe, 7.8, 5, 0.97],
  ]
  MONDE.chiffre = fixe
  MONDE.ancre = [0, 6.4, -3.8]
  MONDE.drapPod = fixe
  MONDE.fixe = true
  MONDE.autour = (reg) =>
    reg.F('autM', () => (i, t, o) => {
      MONDE.repos(i, t, o)
      const A = reg.ancre(4),
        dx = o.x - A[0],
        dy = o.y - A[1],
        d = max(abs(dx), abs(dy)),
        k = floor(d * 1.6 - t * 1.4)
      if (d < 7.5) {
        const c = bl[((k % 5) + 5) % 5]
        o.r = c[0]
        o.g = c[1]
        o.b = c[2]
        o.z += 0.5 * pow(max(0, sin(d * 1.6 - t * 1.4)), 6)
      }
    })
}
