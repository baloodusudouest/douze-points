import { rvb, THREE, TAU, pow, abs, cos, sin, hypot, R1, floor, R2, R3, R4, PI } from '../outils.js'
import { monde, V, X, poser, S, CAM, T, G, AU } from './formes.js'
const pet = ['#ffffff', '#ff5f8f', '#5a8cff', '#ffd23f', '#c04ae0', '#ff8a3c'].map(rvb)
export const MONDE = monde({
  nom: 'La nuit de Midsommar',
  pal: ['#16263a', '#6a4a5c', '#ffcf7a', '#7fd4b0'],
  brume: '#4a4350',
  densite: 0.012,
  env: 0.3,
  halo: 0.6,
  cleI: 1.5,
  cle: '#ffc890',
  cleP: [-20, 7, -4],
  contreI: 1.6,
  typo: { f: 'Vollkorn SC', g: 700, t: ['#fffbe8', '#ffe59a', '#f0a44a'], an: 'lettres', c3: '#d8ffe9' },
  or: ['#ffffff', '#ffc53a'],
  ciel: `float h=p.y;vec3 s=mix(vec3(1.,.55,.28),vec3(.30,.33,.50),smoothstep(-.02,.28,h));s=mix(s,vec3(.07,.12,.26),smoothstep(.2,.8,h));float d=length(vec2(u.x+.35,(h-.055)*1.1));s+=vec3(1.4,.9,.4)*(smoothstep(.055,.045,d)+.5*exp(-d*7.));float c=fbm(vec2(u.x*3.+t*.01,h*16.));s=mix(s,vec3(1.,.6,.5),smoothstep(.5,.8,c)*smoothstep(.4,.03,h)*.6);return s*.42;`,
  geo: () => {
    const s = new THREE.Shape()
    for (let i = 0; i <= 60; i++) {
      const a = (i / 60) * TAU,
        r = 0.2 + 0.34 * pow(abs(cos(a * 2.5)), 0.6)
      i ? s.lineTo(cos(a) * r, sin(a) * r) : s.moveTo(cos(a) * r, sin(a) * r)
    }
    const g = new THREE.ShapeGeometry(s),
      p = g.attributes.position
    for (let i = 0; i < p.count; i++) p.setZ(i, hypot(p.getX(i), p.getY(i)) * 0.4)
    g.computeVertexNormals()
    return g
  },
  mat: { rough: 0.6, lueur: 0.42, env: 0.5, double: true },
  voile: 0.4,
  N: 4400,
  serre: 1.8,
  serreT: 1.6,
  cadre: { f: (a) => 0.97 + 0.045 * cos(a * 16), n: 220, c: '#5c8f3a', metal: 0, rough: 0.8, e: 0.17, p: 0.22 },
  sol: { c: '#1d3a1c' },
  rig: [],
  vol: V.pousse(),
  retard: (i, a) => a[i],
  eclat: X.fontaine(10),
  repos: (i, t, o) => {
    if (i % 6 === 0) {
      const k = i % 3,
        a = R1[i] * TAU,
        L = floor(i / 6) % 4
      if (L < 2) {
        const r = 1.5 + (R2[i] - 0.5) * 0.3,
          c = L ? 1 : -1
        poser(o, c * 3 + cos(a) * r, 9 + sin(a) * r, -5 + (R3[i] - 0.5) * 0.3, 0.42, pet[floor(R4[i] * 6)])
      } else poser(o, L === 2 ? (R1[i] - 0.5) * 8 : (R3[i] - 0.5) * 0.5, L === 2 ? 11 + (R2[i] - 0.5) * 0.4 : R1[i] * 13, -5 + (R3[i] - 0.5) * 0.5, 0.42, pet[floor(R4[i] * 6)])
      o.rz = a
    } else {
      const x = (R1[i] - 0.5) * 46,
        z = 9 - R2[i] * 26
      poser(o, x, 0.75 + R3[i] * 0.8 + sin(t * 1.3 + x * 0.5) * 0.08, z, 0.3 + R4[i] * 0.28, pet[floor(R3[i] * 6)], 0.95)
      o.rx = -0.9 + sin(t + x) * 0.15
      o.rz = R4[i] * 6
    }
  },
  draps: [
    [S.dome({ la: 0.9, lb: 0.6, r: 9 }), 7.6, 4.9],
    [S.pente({ i: 0.8 }), 7.8, 6],
    [S.vague({ a: 0.7, f: 3, v: 1.4 }), 7.6, 4.9],
  ],
  chiffre: S.relief({ a: 0.4, f: 0.8, v: 1.2 }),
  mises: ['droite', 'bas', 'gauche'],
  style: CAM.ras(21),
  place: (r, n) => {
    const a = -PI / 2 + (((r % 2 ? 1 : -1) * Math.ceil(r / 2)) / n) * TAU
    return [-cos(a) * 13.4, 2.5 + 0 * r, -sin(a) * -7.2 + -1]
  },
  tas: T.arc(0.34, 0.55),
  unite: 0.46,
  etiq: [0, -0.1, 0.3],
  ancres: { 8: [0, 3.2, 0], 12: [0, 7, 0] },
  cam: {
    8: [
      [0, 0.58, 25, 0.1, 0, 0],
      [0, 0.5, 23.5, 0.1, 0, 0],
    ],
  },
  hTop: 40,
  pTop: 46,
  vide8: 1,
  chemin: (p) => {
    const a = -0.6 + p * TAU * 1.15
    return [sin(a) * 4.6, 1.8 + p * 10.6, -5 + cos(a) * 4.6 + 3]
  },
  base: [0, 6, 0],
  groupe: G.arc(9.6, 6.6, 1.35),
  autour: AU.fleur(0.5, 0.75, { k: 5, r: 3.8, l: 3.6 }),
  entree: (p) => {
    const a = (1 - p) * 4
    return { x: sin(a) * 9 * (1 - p), z: -(1 - p) * 9 }
  },
  decor(K) {
    const he = K.semis(new THREE.ConeGeometry(0.06, 1.5, 3), K.m('#3f6b2a', { rough: 1 }), 5200, (i) => {
      const a = (i * 0.618034) % 1,
        b = (i * 0.754877) % 1,
        c = (i * 0.56984) % 1
      return [(a - 0.5) * 60, 0.5, 12 - b * 34, (c - 0.5) * 0.5, a * 9, (b - 0.5) * 0.5, 0.7 + c * 0.8, 1, 0.7 + c * 0.8, ['#3f6b2a', '#5a8a34', '#2d5524'][i % 3]]
    })
    const ve = K.m('#3b6b2c', { rough: 0.9 })
    K.mets(K.cyl(0.2, 0.26, 14, 12), ve, 0, 7, -5)
    K.mets(K.cyl(0.16, 0.16, 8.4, 10), ve, 0, 11, -5, [0, 0, PI / 2])
    for (const c of [-1, 1]) K.mets(K.tore(1.5, 0.17, 40), ve, c * 3, 9, -5)
    const ru = K.semis(K.plan(0.18, 4, 1, 1), K.m('#fff', { double: true, rough: 0.6 }), 14, (i) => [0, 0, 0])
    const ma = K.grp(-17, 0, -22)
    K.mets(K.cube(7, 4.4, 5), K.m('#8e2018', { rough: 0.9 }), 0, 2.2, 0, [0, 0.3, 0], 1, ma)
    K.mets(
      K.extr(
        (s) => {
          s.moveTo(-4, 0)
          s.lineTo(0, 3)
          s.lineTo(4, 0)
        },
        5.4,
        0,
      ),
      K.m('#2a2422', { rough: 1 }),
      -0.8,
      4.4,
      -2.6,
      [0, 0.3, 0],
      1,
      ma,
    )
    K.semis(K.cube(0.9, 1.2, 0.1), K.m('#fff', { em: '#ffd48a', emI: 1 }), 2, (i) => [-1.6 + i * 3 + 0.7, 2.2, 2.55 - i * 0.9, 0, 0.3, 0], ma)
    K.semis(new THREE.ConeGeometry(1.6, 8, 8), K.m('#152a22', { rough: 1 }), 46, (i) => [(i - 22.5) * 2.1, 3.4, -30 - R1[i] * 8, 0, 0, 0, 0.7 + R2[i] * 0.7])
    K.mets(K.plan(60, 9), K.m('#e89a6a', { metal: 0.9, rough: 0.15 }), 10, 0.12, -22, [-PI / 2, 0, 0])
    const da = K.semis(
      K.tour(
        [
          [0.75, 0],
          [0.6, 0.7],
          [0.3, 1.5],
          [0.26, 1.7],
          [0.3, 2.2],
          [0.1, 2.45],
          [0.19, 2.6],
          [0.19, 2.85],
          [0, 3],
        ],
        16,
      ),
      K.m('#ffffff', { rough: 0.7 }),
      16,
      (i) => [0, 0, 0],
    )
    return (t, m) => {
      const f = (i) => {
        const a = (i / 16) * TAU + t * 0.35
        return [cos(a) * 7, abs(sin(t * 3 + i * PI)) * 0.22, sin(a) * 4.2 - 5, 0, 0, sin(t * 3 + i) * 0.06, 1, 1, 1, ['#fff6ea', '#22406a', '#fff6ea', '#7a2430'][i % 4]]
      }
      da.poser(m === 8 ? (i) => [0, -9, 0] : f)
      ru.poser((i) => {
        const a = (i / 14) * TAU + t * 0.35
        return [cos(a) * 1.5, 11.5 + sin(t + i) * 0.2, -5 + sin(a) * 1.5, 0.5 * sin(a), -a, 0.5 * cos(a), 1, 1, 1, i % 2 ? '#ffd23f' : '#3a78d8']
      })
    }
  },
})
