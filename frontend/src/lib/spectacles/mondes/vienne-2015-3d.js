import { rvb, THREE, PI, abs, TAU, floor, R1, R2, sin, cos, R3, pow, max } from '../outils.js'
import { monde, V, X, poser, S, CAM, G, AU } from './formes.js'
const lai = ['#ffcf6a', '#c98a34', '#fff0c0', '#b8c4d0'].map(rvb)
export const MONDE = monde({
  nom: 'La symphonie mécanique',
  pal: ['#0b0806', '#35200f', '#ffc561', '#6fd0ff'],
  brume: '#150e08',
  densite: 0.011,
  env: 0.8,
  halo: 0.55,
  cleI: 1.1,
  cle: '#ffe6bb',
  typo: { f: 'Federo', t: ['#fff6da', '#ffd27a', '#b97f2c'], an: 'bascule', c3: '#cfeaff' },
  or: ['#ffffff', '#ffe2b0'],
  ciel: `float h=p.y;return mix(vec3(.075,.045,.022),vec3(.008,.006,.006),smoothstep(-.1,.6,h));`,
  geo: () => new THREE.CapsuleGeometry(0.27, 0.4, 4, 12).rotateX(PI / 2),
  mat: { metal: 1, rough: 0.2, lueur: 0.26, env: 2 },
  voile: 0.72,
  sombre: 0.3,
  N: 3800,
  dv: 2,
  serre: 1.9,
  serreT: 1.7,
  cadre: { f: (a) => (abs((((a * 20) / TAU) % 1) - 0.5) > 0.22 ? 1.02 : 0.94), n: 320, c: '#d6a146', metal: 1, rough: 0.25, e: 0.16, p: 0.3 },
  sol: { miroir: 0.55, c: '#160c06', motif: 'vec2 q=m.xz*vec2(.2,1.);b*=.5+n2(vec2(q.x*2.,q.y*8.));' },
  rig: [-12, 12].map((x) => ({ p: [x, 17, 4], r: [-0.3, -x * 0.035], bal: 0.1, l: 22, w: 4, i: 0.32, c: '#ffd48a' })),
  vol: V.mecanique(),
  retard: (i, a, b) => (i % 48) / 48,
  eclat: X.saute(2.2),
  // picots d'un cylindre de boîte à musique
  repos: (i, t, o) => {
    const r = floor(R1[i] * 72),
      a = (floor(R2[i] * 90) / 90) * TAU - t * 0.5,
      x = (r - 35.5) * 0.36,
      R5 = 4.25
    poser(o, x, 5.2 + sin(a) * R5, -7 + cos(a) * R5, 0.24, lai[i % 3])
    o.rx = -a
    o.ry = 0
    if (R3[i] > 0.86) {
      const k = i % 26
      o.x = (k - 12.5) * 1
      o.y = 1.2
      o.z = -2.4 + (i % 7) * 0.1
      o.s = 0
    }
  },
  draps: [
    [S.tambour({ k: 1.6, tour: 0 }), 9.4, 4.6],
    [S.lames({ n: 12, a: 0.3, v: 2 }), 7.6, 4.9],
    [S.cylindre({ r: 7 }), 7.6, 4.8],
  ],
  chiffre: S.cylindre({ r: 8 }),
  mises: ['bas', 'droite', 'gauche'],
  style: CAM.epaule(21),
  place: (r, n) => [(r - (n - 1) / 2) * 1.02, 0.9, 1],
  tas: (j, o) => {
    o.y += 0.3 + j * 0.285
    o.x += 0
    o.rx = PI / 2
    o.z += 0
  },
  unite: 0.62,
  etiq: [0, -0.35, 0.7],
  ancres: { 8: [0, 7, 0] },
  cam: {
    8: [
      [0, 0.06, 25, 0.1, 0, 0],
      [0, 0.06, 24, 0.1, 0, 0],
    ],
  },
  hTop: 34,
  pTop: 42,
  vide8: 0,
  chemin: (p) => {
    const a = -1.5 + p * 3.5
    return [-3 + p * 7.4, 5.6 + sin(a - 0.3) * 4.8 + p * 1.5, 1 + cos(a) * 1.4]
  },
  base: [0, 6.4, 0],
  groupe: G.arc(9.5, 6.8, 1.35),
  autour: AU.soleil(0.6, 0.5, { k: 26, l: 5, r: 4.3, v: 0.5 }),
  entree: (p) => ({ rz: (1 - p) * TAU, x: (1 - p) * 14 }),
  decor(K) {
    const lt = K.m('#c8923a', { metal: 1, rough: 0.25 }),
      ac = K.m('#c4ccd6', { metal: 1, rough: 0.16 }),
      bo = K.m('#3a1c0c', { rough: 0.35 })
    const cy = K.grp(0, 5.2, -7)
    K.mets(K.cyl(4.1, 4.1, 27, 72), lt, 0, 0, 0, [0, 0, PI / 2], 1, cy)
    for (const c of [-1, 1]) K.semis(K.cube(0.5, 0.7, 0.5), lt, 36, (i) => [c * 14, cos((i / 36) * TAU) * 4.6, sin((i / 36) * TAU) * 4.6, (i / 36) * TAU, 0, 0], cy)
    const pe = K.semis(K.cube(0.8, 0.16, 5.6), ac, 26, (i) => [0, 0, 0])
    K.mets(K.cube(30, 1, 2), lt, 0, 0.55, 3)
    for (const c of [-1, 1]) K.mets(K.cube(1, 11, 8), bo, c * 16, 5.5, -6)
    K.mets(K.cube(34, 1, 12), bo, 0, 0.05, -4)
    const couv = K.grp(0, 11, -12)
    K.mets(K.cube(33, 15, 0.6), bo, 0, 7.5, 0, [0, 0, 0], 1, couv)
    K.mets(K.cube(28, 11, 0.2), K.m('#5a1626', { rough: 0.9 }), 0, 7.5, 0.4, [0, 0, 0], 1, couv)
    for (let k = 0; k < 5; k++) K.mets(K.cube(24, 0.05, 0.1), K.lum('#ffc561', 1.1), 0, 5.4 + k * 1.05, 0.6, [0, 0, 0], 1, couv)
    couv.rotation.x = -0.2
    const no = K.semis(K.boule(0.34, 14), K.lum('#ffe6a8', 1.6), 18, (i) => [0, 0, 0], couv)
    const vo = K.grp(18.4, 5.2, -7)
    K.mets(K.tore(3, 0.3, 50), lt, 0, 0, 0, [0, PI / 2, 0], 1, vo)
    K.semis(K.cyl(0.14, 0.14, 6, 8), lt, 3, (i) => [0, 0, 0, (i * PI) / 3, 0, 0], vo)
    return (t, m, E) => {
      cy.rotation.x = -t * 0.5
      vo.rotation.x = -t * 0.5
      pe.poser((i) => {
        const k = pow(max(0, sin(t * 3.1 + i * 2.4)), 14)
        return [(i - 12.5) * 1.12, 1 + k * 0.12, 0.2, k * 0.09, 0, 0]
      })
      no.poser((i) => {
        const u = ((i / 18 + t * 0.06) % 1) * 24 - 12
        return [u, 5.4 + ((i * 5) % 9) * 0.525, 0.75, 0, 0, 0, 1, 0.8, 0.6]
      })
    }
  },
})
