import { rvb, THREE, sin, cos, R1, PI, R2, R3, abs, pas, mix } from '../outils.js'
import { monde, V, X, poser, S, CAM, T, G, AU } from './formes.js'
const orf = ['#ffd876', '#c98e2c', '#fff0b8'].map(rvb)
export const MONDE = monde({
  nom: 'Grande opera',
  pal: ['#120305', '#4a0a14', '#ffc766', '#ff4a4a'],
  brume: '#1c0609',
  densite: 0.01,
  env: 0.6,
  halo: 0.8,
  cleI: 1,
  cle: '#ffe3b8',
  typo: { f: 'Bodoni Moda', g: 900, t: ['#fff7dc', '#ffd06a', '#a86a1c'], an: 'montee', c3: '#ffd9b0' },
  or: ['#ffe39a', '#b87a22'],
  ciel: `return vec3(.03,.006,.008);`,
  geo: () => {
    const g = new THREE.PlaneGeometry(1, 1, 3, 3),
      p = g.attributes.position
    for (let i = 0; i < p.count; i++) p.setZ(i, 0.16 * sin(p.getX(i) * 5) + 0.12 * cos(p.getY(i) * 6))
    g.computeVertexNormals()
    return g
  },
  mat: { metal: 0.85, rough: 0.26, lueur: 0.34, env: 2, double: true },
  N: 3800,
  serre: 1.12,
  cadre: { f: (a) => 1 + 0.035 * cos(a * 24), ly: 1.1, n: 240, c: '#d9a441', metal: 1, rough: 0.25, e: 0.2, p: 0.25 },
  sol: { miroir: 0.4, c: '#1c0f08', motif: 'float k=fract(m.x*.55);b*=mix(1.3,.35,smoothstep(.46,.5,abs(k-.5)))*(.7+.5*n2(vec2(floor(m.x*.55)*5.,m.z*.8)));' },
  rig: [-14, -7, 7, 14].map((x, k) => ({ p: [x, 20, 8], r: [-0.55, -x * 0.022], bal: 0.12, l: 28, w: 3.4, i: 0.34, c: k % 2 ? '#ffe0a8' : '#ff7a5a' })),
  vol: V.envol(),
  retard: (i, a) => a[i],
  eclat: X.fontaine(12),
  repos: (i, t, o) => {
    const a = R1[i] * PI,
      k = i % 3,
      R5 = 13.5 + (R2[i] - 0.5) * 0.8
    if (k) {
      poser(o, cos(a) * R5, 5.4 + sin(a) * 10.6, -7.5, 0.36, orf[i % 3], 0.9)
      o.rz = a
    } else {
      const y = (R3[i] * 18 - t * 0.7 + 180) % 18
      poser(o, (R1[i] - 0.5) * 24, y, -4 + R2[i] * 8, 0.22, orf[i % 3])
      o.rx = t * 2 + i
      o.ry = t + i
    }
  },
  draps: [
    [S.vague({ a: 0.9, f: 7, v: 0.8 }), 7.8, 5],
    [S.eventail({ r0: 2.5, o: 1.1, b: 7.6 }), 7.6, 5],
    [S.voile({ b: 2.4 }), 7.6, 5],
  ],
  chiffre: S.relief({ a: 0.3, f: 0.6 }),
  mises: ['bas', 'bas', 'gauche'],
  style: CAM.grue(24),
  place: (r, n) => {
    const k = r < 8 ? 0 : r < 17 ? 1 : 2,
      m = [8, 9, 9][k],
      q = r - [0, 8, 17][k],
      c = q < m / 2 ? -1 : 1,
      s = c < 0 ? q : m - 1 - q,
      a = 0.62 + s * 0.3
    const e = (q - (m - 1) / 2) / ((m - 1) / 2)
    return [e * 12.6, 2.4 + k * 4.4 + e * e * 1, -6 + e * e * 6]
  },
  tas: T.colonne(0.36, 3),
  unite: 0.4,
  etiq: [0, -0.5, 0.8],
  ancres: { 8: [0, 7, 0] },
  cam: {
    8: [
      [0, 0.02, 26, 0.06, 0, 0],
      [0, 0.02, 25, 0.06, 0, 0],
    ],
  },
  hTop: 40,
  pTop: 44,
  vide8: 1,
  chemin: (p, k) => [(k ? 1 : 1) * (-5 + p * 10), 1.8 + p * 10.4 + sin(p * 12) * 0.4, 2 - p * 3],
  base: [0, 6, 0],
  groupe: G.arc(9.6, 7, 1.4),
  autour: AU.soleil(0.5, 0.55, { k: 30, l: 7, r: 4 }),
  entree: (p) => ({ y: (1 - p) * 13 }),
  decor(K) {
    const or = K.m('#d39a3a', { metal: 1, rough: 0.32 }),
      iv = K.m('#e8d6b8', { rough: 0.6 }),
      ro = K.m('#7a1020', { rough: 0.85 })
    const vel = new THREE.MeshStandardMaterial({ color: '#8c0f1f', roughness: 0.78, side: THREE.DoubleSide })
    const rid = [-1, 1].map((c) => {
      const g = K.plan(15, 21, 90, 14),
        p = g.attributes.position
      for (let i = 0; i < p.count; i++) {
        const x = p.getX(i),
          y = p.getY(i)
        p.setZ(i, sin(x * 4.4 + sin(y * 0.3) * 0.4) * 0.55 + sin(x * 2.1) * 0.3)
      }
      g.computeVertexNormals()
      return [K.mets(g, vel, c * 7.4, 10, -8.4), c]
    })
    K.mets(K.plan(34, 5, 80, 6), vel, 0, 18.6, -6.8)
    K.semis(K.boule(0.22, 10), or, 60, (i) => [(i - 29.5) * 0.5, 16.1 + abs(sin(i * 0.42)) * 0.5, -6.5])
    for (const c of [-1, 1])
      for (let k = 0; k < 4; k++)
        for (let b = 0; b < 5; b++) {
          const a = 0.1 + b * 0.27,
            x = c * (19 - b * b * 0.12),
            z = 8 - b * 4.2,
            y = 1.4 + k * 4.4,
            g = K.grp(x, y, z)
          g.rotation.y = -c * (PI / 2 - b * 0.06)
          K.mets(K.cyl(2.1, 1.7, 1.5, 24, false), iv, 0, 0, 0, [0, 0, 0], [1, 1, 0.55], g)
          K.mets(K.tore(2.1, 0.13, 32), or, 0, 0.8, 0, [PI / 2, 0, 0], [1, 0.55, 1], g)
          K.mets(K.cube(3.8, 3, 0.2), ro, 0, 2, -1.1, [0, 0, 0], 1, g)
          K.halo('#ffc070', 0, 2.2, 0.3, 2.6, 0.55, g)
          K.semis(K.boule(0.13, 6), or, 9, (i) => [cos((PI * i) / 8) * 2, -0.1, sin((PI * i) / 8) * 1.1], g)
        }
    K.mets(K.tore(15, 0.9, 90, PI), or, 0, 5, -7, [0, 0, 0], [1, 0.92, 1])
    for (const c of [-1, 1])
      K.mets(
        K.tour(
          [
            [1.1, 0],
            [1, 0.8],
            [0.75, 1.2],
            [0.7, 5],
            [1.05, 5.6],
          ],
          24,
        ),
        iv,
        c * 15,
        0,
        -7,
      )
    const fond = K.mets(
      K.plan(30, 20),
      K.lum('#ffffff', 1, {
        map: K.tex(512, 320, (x, l, h) => {
          const g = x.createLinearGradient(0, 0, 0, h)
          g.addColorStop(0, '#1a1440')
          g.addColorStop(0.55, '#a8503c')
          g.addColorStop(1, '#2a1410')
          x.fillStyle = g
          x.fillRect(0, 0, l, h)
          x.fillStyle = 'rgba(70,26,34,.8)'
          x.beginPath()
          x.moveTo(0, h)
          for (let i = 0; i <= 32; i++) x.lineTo(i * 16, h - 60 - 26 * sin(i * 0.5) - 14 * sin(i * 1.3))
          x.lineTo(l, h)
          x.fill()
          x.fillStyle = 'rgba(38,14,24,.9)'
          x.beginPath()
          x.moveTo(0, h)
          for (let i = 0; i <= 32; i++) x.lineTo(i * 16, h - 30 - 16 * sin(i * 0.7 + 2))
          x.lineTo(l, h)
          x.fill()
        }),
      }),
      0,
      9,
      -14,
    )
    K.foule(60, -20, 20, 14, 17, -3.4, '#060102')
    return (t, m, E) => {
      const o = m === 2 ? pas(t, 0.6, 5.2) : m === 13 ? 1 : 0.82
      rid.forEach(([q, c]) => {
        q.scale.x = mix(1, 0.3, o)
        q.position.x = c * mix(7.4, 13.6, o)
      })
      fond.material.color.setScalar(0.25 + 0.45 * E.e)
    }
  },
})
