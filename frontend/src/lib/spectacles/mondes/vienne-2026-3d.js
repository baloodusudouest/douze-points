import { rvb, hypot, max, abs, bruit, THREE, PI, cos, R1, TAU, R2, sin, R3, R4, pas } from '../outils.js'
import { monde, V, X, poser, S, CAM, T, G, AU, LI } from './formes.js'
const roc = [rvb('#8fa3b8'), rvb('#5d7086'), rvb('#dfe9f5')]
const alt = (x, z) => {
  const d = hypot(x * 0.82, (z + 13) * 1.05)
  return max(0, 21 - d * 1.02) * (0.72 + 0.28 * abs(bruit(x * 0.16, z * 0.19))) + bruit(x * 0.55, z * 0.6) * 1.1 + bruit(x * 1.3, z * 1.2) * 0.35
}
export const MONDE = monde({
  nom: 'La cordée',
  pal: ['#0a1630', '#274a7a', '#ff9a5c', '#7fb7ff'],
  brume: '#2a3a5c',
  densite: 95e-4,
  env: 0.25,
  halo: 0.5,
  typo: { f: 'Oswald', g: 700, t: ['#ffffff', '#e2eefc', '#8fb4dd'], an: 'masque', caps: 1, ls: 0.01, c3: '#ffd7bd' },
  or: ['#ffffff', '#ff9a4a'],
  ciel: `float h=p.y;vec3 s=mix(vec3(1.0,.52,.30),vec3(.16,.28,.56),smoothstep(-.05,.32,h));s=mix(s,vec3(.03,.06,.19),smoothstep(.25,.85,h));float c=fbm(vec2(u.x*2.4+t*.02,h*13.));s=mix(s,vec3(1.,.72,.55),smoothstep(.52,.8,c)*smoothstep(.34,.02,h)*.7);s+=vec3(1.,.7,.4)*exp(-length(vec2(u.x-.5,(h-.1)*1.6))*7.)*(.6+e);return s*.34;`,
  geo: () => {
    const g = new THREE.IcosahedronGeometry(0.46, 0)
    g.scale(0.8, 1.2, 0.8)
    return g
  },
  mat: { rough: 0.28, metal: 0.15, lueur: 0.16, env: 1.4, facettes: true },
  voile: 0.72,
  sombre: 0.25,
  N: 3600,
  taille: 1.05,
  cadre: {
    f: (a) => {
      const k = PI / 3
      return 0.93 / cos((((a % k) + k) % k) - k / 2)
    },
    o: PI / 6,
    c: '#f08a3c',
    metal: 0.6,
    rough: 0.35,
    e: 0.1,
    p: 0.16,
  },
  sol: { c: '#e8eef8', y: -1.2 },
  cle: '#ffb68a',
  cleI: 1.7,
  serre: 1.5,
  cleP: [14, 12, 10],
  contreI: 1.2,
  rig: [],
  vol: V.chute(13),
  retard: (i, a) => a[i],
  eclat: X.gerbe(10, 7),
  repos: (i, t, o) => {
    const a = R1[i] * TAU,
      r = 7 + R2[i] * 16,
      x = cos(a) * r,
      z = -13 + sin(a) * r * 0.8,
      k = roc[i % 3]
    poser(o, x, alt(x, z) + 0.05, z, 0.3 + R3[i] * 0.55, k)
    o.ry = R4[i] * 6
    o.rz = R3[i]
  },
  draps: [
    [S.vague({ a: 1.3, f: 4.5, v: 5 }), 7.4, 4.8],
    [S.pente({ i: 0.75 }), 7.6, 5.6],
    [S.relief({ a: 0.5, f: 1.3, v: 1 }), 7.4, 4.7],
  ],
  chiffre: S.relief({ a: 0.4, f: 1.6, v: 0.6 }),
  mises: ['gauche', 'bas', 'droite'],
  ancre: [0, 8, 2],
  style: CAM.ras(21),
  place: (r, n) => {
    const p = 1 - r / (n - 1),
      c = r % 2 ? 1 : -1
    const x = c * (1.6 + (1 - p) * 13.6) * (r ? 1 : 0),
      z = -4 - p * 5
    return [x, 1 + p * 13.5, z + 4]
  },
  tas: T.pyramide(0.3),
  unite: 0.33,
  etiq: [0, -0.5, 0.6],
  etiqC: 'droite',
  ancres: { 8: [0, 7.2, 0], 13: [0, 12, 0], 14: [0, 9.5, 2] },
  cam: {
    8: [
      [0, 0.06, 25, 0.06, 0, 0],
      [0, 0.04, 23, 0.06, 0, 0],
    ],
  },
  hTop: 40,
  pTop: 50,
  chemin: (p, k) => [-8 + p * 9 + sin(p * 9) * 1.6, 1.5 + p * 14.5, 3.5 - p * 5],
  base: [0, 8, 0],
  vf: [0.12, 0],
  suivre: 0.9,
  podium: [
    [0, 11.6, 1, 2.6],
    [-6.4, 9, 2, 2.2],
    [6.4, 8, 2, 2.2],
  ],
  groupe: G.triangle(3.3, 14.2, 1.35),
  mur: G.escalier(2.2, 4, 0.8, 1.1),
  autour: AU.soleil(0.4, 0.5, { k: 14, r: 4.4, l: 5 }),
  lien: LI.arc(0.42, 0.5, { h: 2.4 }),
  entree: (p) => ({ y: -(1 - p) * 7, x: -(1 - p) * 5 }),
  decor(K) {
    const g = K.plan(74, 54, 150, 110)
    g.rotateX(-PI / 2)
    const p = g.attributes.position,
      c = new Float32Array(p.count * 3),
      n0 = [],
      a = new THREE.Color('#f4f8ff'),
      b = new THREE.Color('#3f4a5b'),
      q = new THREE.Color()
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i),
        z = p.getZ(i) - 13
      p.setY(i, alt(x, z) - 1)
    }
    g.computeVertexNormals()
    const N = g.attributes.normal
    for (let i = 0; i < p.count; i++) {
      q.copy(b).lerp(a, pas(N.getY(i) + bruit(p.getX(i) * 2, p.getZ(i) * 2) * 0.12, 0.42, 0.72))
      c.set([q.r, q.g, q.b], i * 3)
    }
    g.setAttribute('color', new THREE.BufferAttribute(c, 3))
    const m = K.m('#ffffff', { rough: 0.85 })
    m.vertexColors = true
    K.mets(g, m, 0, 0, -13)
    for (const [x, z, s, h] of [
      [-46, -52, 26, 25],
      [-22, -66, 30, 31],
      [24, -62, 28, 28],
      [52, -50, 30, 23],
      [4, -80, 40, 36],
    ])
      K.mets(new THREE.ConeGeometry(s, h, 7, 6), K.m('#c4d2ea', { rough: 1, facettes: true }), x, h / 2 - 6, z, [0, x, 0])
    const sap = K.semis(new THREE.ConeGeometry(0.7, 2.8, 7), K.m('#16302a', { rough: 1 }), 150, (i) => {
      const x = (R1[i] - 0.5) * 60,
        z = 2 + R2[i] * 8
      return [x, max(alt(x, z), -1.2) + 0.3, abs(x) < 11 ? -90 : z, 0, 0, 0, 0.6 + R3[i]]
    })
    const neige = K.semis(new THREE.IcosahedronGeometry(0.05, 0), K.lum('#ffffff', 1), 420, (i) => [0, 0, 0])
    const cor = K.semis(K.cyl(0.05, 0.05, 1, 5), K.m('#ff5a2a', { em: '#ff3a10', emI: 0.6 }), 60, (i) => [0, -20, 0])
    return (t, m3, E) => {
      neige.poser((i) => [((R1[i] * 40 + t * (3 + R4[i] * 3)) % 40) - 20, (R2[i] * 22 - t * 1.2 + 220) % 22, (R3[i] - 0.3) * 20])
      cor.visible = m3 === 11 || m3 === 12
      if (cor.visible)
        cor.poser((i) => {
          const u = (i / 60) * (m3 === 12 ? 1 : 0.2),
            a3 = MONDE.chemin(u),
            b3 = MONDE.chemin(u + 0.018)
          const dx = b3[0] - a3[0],
            dy = b3[1] - a3[1]
          return [(a3[0] + b3[0]) / 2, (a3[1] + b3[1]) / 2 - 1.6, (a3[2] + b3[2]) / 2, 0, 0, -Math.atan2(dx, dy), 1, hypot(dx, dy) * 1.05, 1]
        })
    }
  },
})
