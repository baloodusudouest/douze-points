import { rvb, THREE, sin, max, abs, cos, cl, floor, bruit, PI, hypot } from '../outils.js'
import { monde, V, X, poser, S, CAM, AU } from './formes.js'
const hui = ['#1f4fa8', '#e6b422', '#c8372d', '#f3e4c2', '#2c7a5a', '#7a3a1a', '#0f2350'].map(rvb)
export const MONDE = monde({
  nom: 'Le musée la nuit',
  pal: ['#07080c', '#1c2430', '#ffd58a', '#6fa8ff'],
  brume: '#0b0d13',
  densite: 0.012,
  env: 0.4,
  halo: 0.55,
  cleI: 0.8,
  cle: '#ffe6bd',
  typo: { f: 'Abril Fatface', t: ['#fff8e6', '#f5d58e', '#b98838'], an: 'masque', c3: '#cfe0ff' },
  or: ['#ffd98a', '#4f86e8'],
  ciel: `return vec3(.012,.014,.02);`,
  geo: () => {
    const g = new THREE.SphereGeometry(0.5, 10, 6)
    g.scale(1.5, 0.52, 0.34)
    const p = g.attributes.position
    for (let i = 0; i < p.count; i++) p.setZ(i, p.getZ(i) + 0.05 * sin(p.getY(i) * 40))
    g.computeVertexNormals()
    return g
  },
  mat: { rough: 0.32, lueur: 0.2, env: 1, vernis: 0.6 },
  N: 4600,
  serre: 1.45,
  serreT: 1.3,
  cadre: { f: (a) => (1 / max(abs(cos(a)), abs(sin(a)))) * 0.84, n: 240, ly: 1.15, c: '#c8963c', metal: 1, rough: 0.35, e: 0.24, p: 0.3 },
  sol: { miroir: 0.45, c: '#1c120b', motif: 'vec2 q=m.xz*.6;float a=mod(floor(q.x)+floor(q.y),2.);float w=n2(a>.5?vec2(q.x*2.,q.y*16.):vec2(q.x*16.,q.y*2.));b*=.55+.8*w;' },
  rig: [-10, -3.5, 3.5, 10].map((x) => ({ p: [x, 17, 4], r: [-0.42, -x * 0.02], bal: 0.05, l: 19, w: 3.4, i: 0.3, c: '#ffe2ac' })),
  vol: V.onde(1.6),
  retard: (i, a, b) => cl((i % 77) / 77),
  eclat: X.onde(1.4),
  // une toile abstraite de coups de brosse qui respire
  repos: (i, t, o) => {
    const c = i % 86,
      r = floor(i / 86),
      x = (c / 85 - 0.5) * 25,
      y = 1.6 + (r / 53) * 11.6
    const f = bruit(x * 0.16 + t * 0.05, y * 0.22) * 3 + bruit(x * 0.4, y * 0.5 - t * 0.1)
    poser(o, x, y, -9 + 0.12 * sin(f * 4), 0.3, hui[floor(abs(f) * 2.4 + r * 0.06) % 7], 0.5)
    o.rz = f * 1.3 + sin(t * 0.6 + x) * 0.15
  },
  draps: [
    [
      (u, v, w, h, t, q) => {
        q.x = u * w
        q.y = v * h
        q.z = sin(u * 9 + v * 6) * 0.1
        q.rz = bruit(u * 2, v * 2, t * 0.3) * 0.9
      },
      7.4,
      4.8,
    ],
    [
      (u, v, w, h, t, q) => {
        q.x = u * w
        q.y = v * h
        q.z = 0
        q.rz = PI / 2 + sin(u * 5 + t) * 0.35
      },
      7.2,
      4.8,
    ],
    [
      (u, v, w, h, t, q) => {
        q.x = u * w
        q.y = v * h
        q.z = 0.4 * cos(hypot(u, v) * 6 - t * 2)
        q.rz = Math.atan2(v, u) + PI / 2
      },
      7.4,
      4.8,
    ],
  ],
  chiffre: S.plat(),
  mises: ['droite', 'gauche', 'bas'],
  style: CAM.frontal(21),
  place: (r, n) => {
    const L = [6, 7, 7, 6]
    let k = 0,
      q = r
    while (q >= L[k]) {
      q -= L[k]
      k++
    }
    return [(q - (L[k] - 1) / 2) * 3.7, 11.2 - k * 3.05, -6.8]
  },
  tas: (j, o) => {
    const a = j * 2.4
    o.x += (((j * 7) % 13) / 12 - 0.5) * 2
    o.y += (((j * 5) % 11) / 10 - 0.5) * 1.35
    o.z += j * 6e-3
    o.rz = sin(a) * 1.2
  },
  unite: 0.42,
  etiq: [0, -1.3, 0.5],
  etiqC: 'droite',
  arrive: [0, 0, 12],
  ancres: { 8: [0, 6.7, 0] },
  cam: {
    8: [
      [0, 0.02, 19, 0.06, 0, 0],
      [0, 0.02, 19, 0.06, 0, 0],
    ],
  },
  hTop: 34,
  pTop: 40,
  vide8: 1,
  chemin: (p) => [-6 + p * 14, 5.4 + sin(p * 11) * 2.4 + p * 2, -2],
  base: [0, 6.4, 0],
  suivre: 0.75,
  groupe: (k, n) =>
    [
      [-7.4, 8.6, 1, 1.5],
      [-2.7, 9, 1, 1.35],
      [2, 8.7, 1, 1.5],
      [6.8, 9, 1, 1.35],
      [-9.8, 4.6, 1, 1.2],
      [-5.6, 4.2, 1, 1.35],
      [-1.5, 4.7, 1, 1.35],
      [2.6, 4.2, 1, 1.35],
      [6.6, 4.7, 1, 1.35],
      [10.4, 4.6, 1, 1.2],
    ][k],
  autour: AU.cadre(0.42, 0.34, { lx: 4.4, ly: 4.7, e: 1 }),
  entree: (p) => ({ z: (1 - p) * 7, a: cl(p * 1.5) }),
  decor(K) {
    const mur = K.m('#28333f', { rough: 0.95 }),
      or = K.m('#c08a34', { metal: 1, rough: 0.36 }),
      pl = K.m('#d9d2c4', { rough: 0.7 })
    K.mets(K.cube(46, 17, 0.5), mur, 0, 8.5, -10.6)
    for (const c of [-1, 1]) {
      K.mets(K.cube(0.5, 17, 34), mur, c * 20, 8.5, 6)
      K.mets(K.cube(6, 11, 0.4), or, c * 19.6, 6.5, 0, [0, PI / 2, 0])
      K.mets(K.plan(5.2, 10.2), K.m('#0f1a24', { rough: 0.4 }), c * 19.3, 6.5, 0, [0, (-c * PI) / 2, 0])
    }
    K.mets(K.cube(46, 0.9, 0.8), pl, 0, 16.3, -10.2)
    K.mets(K.cube(46, 0.6, 0.6), pl, 0, 0.3, -10.2)
    const g = K.grp(0, 7.5, -9.6)
    for (const [w, h, x, y] of [
      [28, 1.1, 0, 6.9],
      [28, 1.1, 0, -6.9],
      [1.1, 14.8, -13.5, 0],
      [1.1, 14.8, 13.5, 0],
    ]) {
      K.mets(K.cube(w, h, 0.8), or, x, y, 0, [0, 0, 0], 1, g)
      K.mets(K.cube(w * 0.97, h * 0.4, 1.1), or, x, y, 0, [0, 0, 0], 1, g)
    }
    K.semis(K.boule(0.32, 10), or, 40, (i) => (i < 26 ? [((i % 13) - 6) * 2.1, i < 13 ? 6.9 : -6.9, 0.5] : [i % 2 ? 13.5 : -13.5, (floor((i - 26) / 2) - 3) * 2, 0.5]), g)
    const pt = K.grp(0, 0, -7.4)
    K.semis(
      K.cube(3.1, 2.3, 0.22),
      or,
      26,
      (i) => {
        const p = MONDE.place(i, 26)
        return [p[0], p[1], 0.1]
      },
      pt,
    )
    K.semis(
      K.cube(2.6, 1.8, 0.26),
      K.m('#171a20', { rough: 0.9 }),
      26,
      (i) => {
        const p = MONDE.place(i, 26)
        return [p[0], p[1], 0.14]
      },
      pt,
    )
    const co = K.semis(K.cyl(0.05, 0.07, 1.3, 8), or, 9, (i) => [(i - 4) * 3, 0.65, 6.5])
    for (let i = 0; i < 8; i++)
      K.mets(
        K.tube(
          [
            [(i - 4) * 3, 1.25, 6.5],
            [(i - 3.5) * 3, 0.85, 6.5],
            [(i - 3) * 3, 1.25, 6.5],
          ],
          0.06,
        ),
        K.m('#8c1424', { rough: 0.8 }),
      )
    const lam = [0, 1].map((i) => K.halo('#fff0c8', 0, 0, -9, 9, 0.25))
    return (t, m) => {
      pt.visible = m === 8
      g.visible = m !== 8
      lam.forEach((h, i) => h.position.set(sin(t * 0.5 + i * 3) * 14, 6 + cos(t * 0.7 + i) * 4, -8.8))
    }
  },
})
