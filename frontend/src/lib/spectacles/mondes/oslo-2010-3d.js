import { rvb, THREE, PI, cl, floor, sin, TAU, cos, pow, abs, bruit } from '../outils.js'
import { monde, V, X, poser, S, CAM, G, AU } from './formes.js'
const bou = ['#c8372d', '#e8b84a', '#2f5f8a', '#efe4cc', '#3a6a4a'].map(rvb)
export const MONDE = monde({
  nom: 'La saga',
  pal: ['#070d12', '#1f3a46', '#ffb45a', '#7fc8c0'],
  brume: '#22363e',
  densite: 0.018,
  env: 0.35,
  halo: 0.6,
  cleI: 1.1,
  cle: '#dcecf2',
  cleP: [8, 14, 6],
  typo: { f: 'Uncial Antiqua', t: ['#fff4d8', '#e8c27a', '#a8743a'], an: 'flou', c3: '#c8ece6' },
  or: ['#f0c46a', '#c8472d'],
  ciel: `float h=p.y;vec3 s=mix(vec3(.24,.30,.32),vec3(.03,.06,.09),smoothstep(-.05,.5,h));float c=fbm(vec2(u.x*2.6+t*.03,h*7.-t*.01));s=mix(s,s*1.7+vec3(.06,.04,.02),smoothstep(.45,.8,c)*.6);s+=vec3(.6,.35,.12)*exp(-length(vec2(u.x*1.2,(h-.04)*3.))*4.)*(.4+e*.7);return s*.6;`,
  geo: () => {
    const g = new THREE.LatheGeometry(
      [
        [0, 0.24],
        [0.14, 0.2],
        [0.17, 0.12],
        [0.44, 0.06],
        [0.48, 0],
        [0.44, -0.03],
        [0, -0.02],
      ].map((p) => new THREE.Vector2(...p)),
      18,
    )
    g.rotateX(PI / 2)
    return g
  },
  mat: { rough: 0.5, metal: 0.25, lueur: 0.2, env: 0.9 },
  N: 3200,
  serre: 1.32,
  serreT: 1.25,
  cadre: { f: (a) => 1, n: 100, c: '#8a5a2c', metal: 0.2, rough: 0.7, e: 0.17, p: 0.22 },
  sol: { miroir: 0.6, onde: 1.6, c: '#0a1a20' },
  rig: [],
  vol: V.arc(4, 1.5),
  retard: (i, a, b) => cl(((i % 68) / 68) * 0.6 + a[i] * 0.4),
  eclat: X.saute(4),
  // boucliers accrochés aux bordages de la flotte
  repos: (i, t, o) => {
    const f = i % 5,
      k = floor(i / 5),
      n = 34,
      c = k % n,
      r = floor(k / n) % 2,
      vis = k < n * 2
    const X0 = [0, -15, 15, -8.5, 9][f],
      Z0 = [-3, -10, -11, -19, -20][f],
      sc = [1, 0.8, 0.8, 0.62, 0.6][f],
      u = (c / (n - 1)) * 2 - 1
    const x = u * 7.6,
      y = 2.3 + u * u * 1.7 + r * 0,
      b = sin(t * 0.8 + f * 1.7) * 0.12
    if (!vis) {
      o.s = 0
      o.y = -6
      return
    }
    poser(o, X0 + x * sc + sin(t * 0.07 + f) * 1.2, (y + b) * sc - 0.2, Z0 + (1.75 - u * u * 1.1) * sc * (r ? -1 : 1), 1.02 * sc * (r ? 0.9 : 1), bou[(c + f) % 5], 0.9)
    o.ry = u * 0.4 * (r ? -1 : 1) + (r ? PI : 0)
  },
  draps: [
    [S.voile({ b: 2.6 }), 7.4, 4.9],
    [S.vague({ a: 0.9, f: 3, v: 2 }), 7.4, 4.9],
    [S.voile({ b: 2 }), 7.4, 4.9],
  ],
  chiffre: S.voile({ b: 1.4 }),
  mises: ['bas', 'droite', 'gauche'],
  style: CAM.travelling(22),
  place: (r, n) => {
    const k = r % 2,
      c = floor(r / 2)
    return [(c - (Math.ceil(n / 2) - 1) / 2) * 2.2 + (k - 0.5) * 1.1, k ? 5.4 : 1.7, k ? -3 : 3]
  },
  tas: (j, o) => {
    const n = 8,
      k = floor(j / n),
      a = ((j % n) / n) * TAU + k * 0.4,
      r = k ? 0.3 + k * 0.3 : 0.34
    o.x += cos(a) * r
    o.y += 1 + sin(a) * r
    o.z += k * 0.05
  },
  unite: 0.4,
  etiq: [0, -0.35, 0.3],
  ancres: { 8: [0, 5, 0] },
  cam: {
    8: [
      [0, 0.06, 24, 0.08, 0, 0],
      [0, 0.06, 27.5, 0.04, 0, 0],
    ],
  },
  voile: 0.45,
  hTop: 38,
  pTop: 44,
  vide8: 1,
  chemin: (p) => [-6.5 + p * 13.5 + sin(p * 7), 3.6 + p * 6.6, 5 - p * 12],
  base: [0, 6, 0],
  suivre: 0.75,
  groupe: G.arc(9.6, 6.8, 1.35),
  autour: AU.anneau(0.8, 0.28, { r: 5, e: 1.6, v: 0.3 }),
  entree: (p) => ({ x: (1 - p) * 18, y: sin(p * 6) * (1 - p) * 2, rz: (1 - p) * 5 }),
  decor(K) {
    const bo = K.m('#4a2e1a', { rough: 0.75 }),
      cl0 = K.m('#c89a4a', { metal: 0.8, rough: 0.4 })
    const nef = (x, z, s, c) => {
      const g = K.grp(x, 0, z)
      g.scale.setScalar(s)
      const N = 26,
        co = K.plan(16, 1, N, 8),
        p = co.attributes.position
      for (let i = 0; i < p.count; i++) {
        const u = p.getX(i) / 8,
          v = p.getY(i) * 2
        const w = 1.8 * (1 - pow(abs(u), 3)),
          a = (v * PI) / 2
        p.setXYZ(i, u * 8, -cos(a) * (1.7 * (1 - u * u * 0.4)) + 1.8 + pow(abs(u), 3) * 3 + abs(v) * 0.5, sin(a) * w)
      }
      co.computeVertexNormals()
      K.mets(co, K.m('#5a3820', { rough: 0.7, double: true }), 0, 0, 0, [0, 0, 0], 1, g)
      for (const c22 of [-1, 1])
        K.mets(
          K.tube(
            [
              [c22 * 7.4, 3.4, 0],
              [c22 * 8.6, 5.4, 0],
              [c22 * 8.9, 7.4, 0],
              [c22 * 8.1, 8.4, 0],
              [c22 * 7.5, 7.7, 0],
              [c22 * 8, 7.2, 0],
            ],
            0.24,
            50,
          ),
          bo,
          0,
          0,
          0,
          [0, 0, 0],
          1,
          g,
        )
      K.mets(K.cyl(0.14, 0.2, 11, 10), bo, 0, 7, 0, [0, 0, 0], 1, g)
      K.mets(K.cyl(0.1, 0.1, 9, 8), bo, 0, 11.4, 0, [0, 0, PI / 2], 1, g)
      const vo = K.plan(8.4, 6, 24, 12),
        q = vo.attributes.position
      for (let i = 0; i < q.count; i++) {
        const a = q.getX(i) / 4.2,
          b = q.getY(i) / 3
        q.setZ(i, cos((a * PI) / 2) * cos((b * PI) / 2) * 1.5)
      }
      vo.computeVertexNormals()
      const tx = K.tex(256, 128, (e, l, h) => {
        for (let i = 0; i < 8; i++) {
          e.fillStyle = i % 2 ? '#e8dcc0' : c
          e.fillRect(i * 32, 0, 32, h)
        }
        e.fillStyle = 'rgba(0,0,0,.12)'
        for (let i = 0; i < 300; i++) e.fillRect(Math.random() * l, Math.random() * h, 20, 1)
      })
      const voile = K.mets(vo, K.m('#fff', { map: tx, double: true, rough: 1 }), 0, 8.3, 0.3, [0, 0, 0], 1, g)
      K.semis(K.cyl(0.05, 0.05, 6, 5), bo, 12, (i) => [((i % 6) - 2.5) * 2, 1.2, i < 6 ? 2.6 : -2.6, i < 6 ? 0.9 : -0.9, 0, 0], g)
      K.semis(K.boule(0.12, 8), K.lum('#ffb45a', 2.6), 2, (i) => [i ? 7.2 : -7.2, 4.2, 0.4], g)
      K.halo('#ffb45a', 7.2, 4.2, 0.6, 3.4, 0.8, g)
      return [g, voile]
    }
    const F = [nef(0, -3, 1, '#a82a24'), nef(-15, -10, 0.8, '#2f5f7a'), nef(15, -11, 0.8, '#c8963a'), nef(-8.5, -19, 0.62, '#3a6a4a'), nef(9, -20, 0.6, '#a82a24')]
    const ro = K.m('#26343a', { rough: 1, facettes: true })
    for (const c of [-1, 1])
      for (let i = 0; i < 6; i++) {
        const g = new THREE.IcosahedronGeometry(9 + ((i * 7) % 4) * 2, 2),
          p = g.attributes.position
        for (let k = 0; k < p.count; k++) {
          const x = p.getX(k),
            y = p.getY(k),
            z = p.getZ(k),
            f = 1 + 0.16 * bruit(x * 0.5, y * 0.4, z * 0.5)
          p.setXYZ(k, x * f, y * f * 1.9, z * f)
        }
        g.computeVertexNormals()
        K.mets(g, ro, c * (27 - i * 0.6), 2, 2 - i * 11, [0, i * 2, 0])
      }
    K.semis(K.cube(0.16, 26, 0.1), K.lum('#c8e6ea', 0.5, { alpha: 0.35 }), 5, (i) => [[-17.5, 18, -18, 17, 18.4][i], 8, [-14, -20, -32, -36, -8][i]])
    const br = [0, 1, 2, 3, 4].map((i) => K.halo('#9fc0c4', 0, 1.6, 0, 26, 0.1))
    const N8 = [0, 1, 2, 3, 4]
    return (t, m, E) => {
      F.forEach(([g, v], i) => {
        const X0 = [0, -15, 15, -8.5, 9][i],
          sc = [1, 0.8, 0.8, 0.62, 0.6][i]
        g.visible = m !== 8 && !((m === 3 || m === 13 || m === 4 || m === 12) && i === 0)
        g.position.x = X0 + sin(t * 0.07 + i) * 1.2
        g.position.y = sin(t * 0.8 + i * 1.7) * 0.12 * sc - 0.2
        g.rotation.z = sin(t * 0.6 + i) * 0.02
        v.scale.z = 1 + 0.2 * sin(t * 1.3 + i)
      })
      br.forEach((h, i) => h.position.set(((i * 13 + t * 0.8) % 60) - 30, 1.4, -4 - i * 4))
    }
  },
})
