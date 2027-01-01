import { rvb, THREE, PI, sin, floor, cl, abs, pas, cos } from '../outils.js'
import { monde, V, X, poser, S, CAM, G, AU } from './formes.js'
const fil = ['#ff2036', '#fff4e2', '#ffb43c', '#f7f0e2'].map(rvb)
export const MONDE = monde({
  nom: 'La broderie vivante',
  pal: ['#0f0a0c', '#2c1418', '#ff3b4a', '#ffe9c9'],
  brume: '#180e10',
  densite: 0.01,
  env: 0.35,
  halo: 0.5,
  cleI: 1.5,
  cle: '#fff0dc',
  cleP: [-14, 12, 12],
  typo: { f: 'Forum', t: ['#ffffff', '#ffe9c9'], an: 'masque', lueur: 'rgba(227,18,43,.6)', c3: '#ffb8ae' },
  or: ['#ff2f45', '#ff8a5c'],
  ciel: `float h=p.y;return mix(vec3(.07,.025,.03),vec3(.01,.006,.01),smoothstep(-.1,.6,h));`,
  geo: () => {
    const a = new THREE.CapsuleGeometry(0.13, 0.95, 3, 8)
    a.rotateZ(PI / 4)
    const b = new THREE.CapsuleGeometry(0.13, 0.95, 3, 8)
    b.rotateZ(-PI / 4)
    b.translate(0, 0, 0.13)
    const m = new THREE.BufferGeometry()
    for (const k of ['position', 'normal']) {
      const x = new Float32Array(a.attributes[k].array.length * 2)
      x.set(a.attributes[k].array)
      x.set(b.attributes[k].array, a.attributes[k].array.length)
      m.setAttribute(k, new THREE.BufferAttribute(x, 3))
    }
    const n = a.attributes.position.count
    m.setIndex([...a.index.array, ...Array.from(b.index.array, (q) => q + n)])
    return m
  },
  mat: { rough: 0.55, lueur: 0.2, env: 0.6 },
  N: 4400,
  serre: 1.06,
  serreT: 1.05,
  cadre: { f: (a) => 1, n: 100, c: '#c9995c', metal: 0, rough: 0.5, e: 0.11, p: 0.3 },
  sol: { miroir: 0.2, c: '#120a0c' },
  rig: [],
  vol: (p, i, a, b, t) => {
    const q = p * p * (3 - 2 * p),
      k = sin(p * PI)
    V.lerp(a, b, q)
    a.z += k * 3.4
    a.y += k * sin(i * 0.11 + p * 6) * 1.2
  },
  retard: (i, a, b) => {
    const c = i % 74,
      r = floor(i / 74)
    return cl((r + (r % 2 ? 1 - c / 74 : c / 74)) / 60)
  },
  eclat: X.onde(1.2),
  // frises géométriques au point de croix
  repos: (i, t, o) => {
    const L = 88,
      c = i % L,
      r = floor(i / L),
      m = (c % 22) - 10.5,
      y = (r % 25) - 12,
      d = abs(m) + abs(y)
    const et = abs(d - 10) < 1.1 || abs(d - 5) < 0.8 || (abs(abs(m) - abs(y)) < 0.6 && d < 13) || d < 1.6 || abs(y) > 10.6
    const x = (c - L / 2 + 0.5) * 0.34,
      Y = 14.4 - r * 0.285,
      w = sin(x * 0.3 - t * 0.9) * 0.5 + sin(Y * 0.4 + t * 0.6) * 0.25
    const v = et ? 1 : 0
    poser(o, x, Y, -5.4 + w, 0.31 * v, d % 6 < 3 ? fil[0] : (c + r) % 5 ? fil[1] : fil[2], 0.95)
  },
  draps: [
    [S.voile({ b: 1.8 }), 7.6, 4.9],
    [S.vague({ a: 0.8, f: 2.4, v: 1.3 }), 7.6, 4.9],
    [S.cylindre({ r: 9, creux: true }), 7.6, 4.9],
  ],
  chiffre: S.vague({ a: 0.3, f: 2, v: 1 }),
  mises: ['bas', 'gauche', 'droite'],
  style: CAM.orbite(21),
  place: (r, n) => {
    const k = floor(r / 13),
      q = r % 13
    return [k ? 1.2 : -13.2, 13 - q * 0.96, -3]
  },
  tas: (j, o) => {
    o.x += 0.3 + floor(j / 2) * 0.36
    o.y += ((j % 2) - 0.5) * 0.36
  },
  unite: 0.37,
  etiq: [-0.75, 0, 0.3],
  etiqC: 'droite',
  ancres: { 8: [0, 7.1, 0] },
  cam: {
    8: [
      [0, 0.01, 22, 0.05, 0, 0],
      [0, 0.01, 20.5, 0.05, 0, 0],
    ],
  },
  hTop: 34,
  pTop: 38,
  vj: 0,
  vide8: 1,
  top5: [1830, 300, 'd'],
  chemin: (p, k) => {
    const v = p * 5,
      e = floor(v),
      f = v - e
    return [-6 + v * 2.6, 2.4 + (e + pas(f, 0.1, 0.9)) * 1.9 + sin(v * PI) * 0.3, 1]
  },
  base: [0, 6, 0],
  groupe: G.cercle(4, 6.4, 1.25),
  autour: AU.fleur(0.42, 0.7, { k: 4, r: 4, l: 4.4 }),
  entree: (p) => ({ z: (1 - p) * 12, ry: (1 - p) * 2 }),
  decor(K) {
    const lin = K.tex(
      256,
      256,
      (x, l, h) => {
        x.fillStyle = '#2b2226'
        x.fillRect(0, 0, l, h)
        for (let i = 0; i < 256; i += 4) {
          x.fillStyle = `rgba(150,125,120,${0.12 + Math.random() * 0.16})`
          x.fillRect(i, 0, 1.6, h)
          x.fillRect(0, i, l, 1.6)
        }
      },
      [10, 6],
    )
    const g = K.plan(36, 19, 90, 40),
      m = K.mets(g, K.m('#ffffff', { map: lin, bump: lin, bumpS: 2, rough: 0.95, double: true }), 0, 7.6, -5.9),
      P0 = g.attributes.position.array.slice()
    const bois = K.m('#a8743c', { rough: 0.5 })
    K.mets(K.cyl(0.45, 0.45, 40, 20), bois, 0, 16.8, -5.6, [0, 0, PI / 2])
    K.mets(K.cyl(0.45, 0.45, 40, 20), bois, 0, -1.4, -5.6, [0, 0, PI / 2])
    const ac = K.m('#e8ebf0', { metal: 1, rough: 0.12 }),
      ai = K.grp()
    K.mets(
      K.tour(
        [
          [0, -4],
          [0.1, -3],
          [0.17, 0],
          [0.19, 3],
          [0.1, 3.6],
          [0, 3.7],
        ],
        16,
      ),
      ac,
      0,
      0,
      0,
      [0, 0, 0],
      1,
      ai,
    )
    K.mets(K.tore(0.26, 0.07, 24), ac, 0, 3.5, 0, [0, 0, 0], [0.6, 1.6, 1], ai)
    let filM = K.mets(new THREE.BufferGeometry(), K.m('#e3122b', { rough: 0.6, em: '#5a0510', emI: 0.6 }))
    const bob = [-15.5, 15.5].map((x) => {
      const q = K.grp(x, 1.7, 4)
      K.mets(K.cyl(1.3, 1.3, 0.3, 30), bois, 0, 1.5, 0, [0, 0, 0], 1, q)
      K.mets(K.cyl(1.3, 1.3, 0.3, 30), bois, 0, -1.5, 0, [0, 0, 0], 1, q)
      K.semis(K.tore(1.02, 0.1, 30), K.m('#e3122b', { rough: 0.6 }), 14, (i) => [0, -1.25 + i * 0.19, 0, PI / 2, 0, 0], q)
      return q
    })
    let dern = -9
    return (t, mo, E) => {
      const p = g.attributes.position
      for (let i = 0; i < p.count; i++) p.array[i * 3 + 2] = sin(P0[i * 3] * 0.3 - t * 0.9) * 0.5 + sin((P0[i * 3 + 1] + 7.6) * 0.4 + t * 0.6) * 0.25
      p.needsUpdate = true
      if (abs(t - dern) > 0.15) g.computeVertexNormals()
      const v = t * (mo === 3 ? 2.6 : 1.3),
        Q = mo === 12 ? E.pos : null
      const x = Q ? Q[0] + 2.4 : sin(v * 0.7) * 11,
        y = Q ? Q[1] + 1.4 : 7 + cos(v * 0.5) * 4,
        z = 2.6 + abs(sin(v * 2)) * 1.4
      ai.visible = filM.visible = ![1, 4, 8].includes(mo) // jamais devant un visage
      ai.position.set(x, y, z)
      ai.rotation.set(0.9, 0, -0.7 + sin(v) * 0.3)
      if (ai.visible && abs(t - dern) > 0.03) {
        filM.geometry.dispose()
        filM.geometry = K.tube(
          [
            [-15.5, 2, 4],
            [-9 + sin(v) * 2, 3 + cos(v), 4],
            [x - 4, y - 3 + sin(v * 1.3), z + 0.5],
            [x + 1.6, y + 2.4, z + 1.8],
          ],
          0.07,
          50,
        )
      }
      dern = t
      bob.forEach((b) => (b.rotation.y = t * 1.5))
    }
  },
})
