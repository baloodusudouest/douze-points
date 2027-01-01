import { rvb, abs, max, floor, THREE, PI, TAU, cos, cl, sin, bruit, R1, R2, R3 } from '../outils.js'
import { monde, V, X, poser, S, CAM, G, AU } from './formes.js'
const lain = ['#a3172a', '#e8c98a', '#1c3a6a', '#d9622a', '#f3e6cc', '#2a6a5a'].map(rvb)
const tapis = (x, z, L, H) => {
  const a = abs(x) / L,
    b = abs(z) / H,
    m = max(a, b)
  if (m > 0.94) return 1
  if (m > 0.8) return floor((a > b ? z : x) * 1.6 + 50) % 2 ? 2 : 4
  if (m > 0.75) return 1
  const d = abs(((x + 40) % 5) - 2.5) / 2.5 + abs(z) / (H * 0.62)
  if (d < 0.28) return 4
  if (d < 0.5) return 3
  if (d < 0.72) return 5
  if (d < 0.84) return 1
  return (floor(x * 1.3 + 60) + floor(z * 1.3 + 60)) % 5 === 0 ? 2 : 0
}
export const MONDE = monde({
  nom: 'Le tapis volant',
  pal: ['#0a1024', '#3a2450', '#ffb45c', '#e8485a'],
  brume: '#231a3a',
  densite: 0.011,
  env: 0.25,
  halo: 0.55,
  cleI: 1.5,
  cle: '#ffd9b0',
  cleP: [-14, 16, 10],
  typo: { f: 'Cormorant SC', g: 700, t: ['#fff3da', '#f2cf8c', '#c47a3a'], an: 'masque', c3: '#ffd3c4' },
  or: ['#f3d48e', '#b8243a'],
  ciel: `float h=p.y;vec3 s=mix(vec3(.75,.32,.22),vec3(.20,.13,.30),smoothstep(-.03,.25,h));s=mix(s,vec3(.018,.03,.10),smoothstep(.15,.7,h));float c=fbm(vec2(u.x*2.4-t*.05,h*9.));s=mix(s,vec3(.95,.5,.4),smoothstep(.5,.8,c)*smoothstep(.5,.05,h)*.55);s+=etoiles(u*44.,.10)*smoothstep(.2,.6,h);vec2 m2=vec2(u.x+.6,u.y-.5);float l=smoothstep(.075,.07,length(m2))-smoothstep(.075,.07,length(m2-vec2(.032,.012)));s+=vec3(1.,.93,.75)*max(l,0.);return s*.6;`,
  geo: () => {
    const g = new THREE.CylinderGeometry(0.3, 0.5, 0.62, 7).rotateX(PI / 2)
    return g
  },
  mat: { rough: 1, lueur: 0.16, env: 0.25 },
  voile: 0.66,
  N: 4800,
  serre: 1.08,
  serreT: 1.1,
  cadre: {
    f: (a) => {
      const k = TAU / 8
      return 0.98 + 0.06 * cos(a * 8)
    },
    n: 180,
    c: '#a3172a',
    metal: 0,
    rough: 1,
    e: 0.15,
    p: 0.12,
  },
  sol: { c: '#5a3a2c', y: -9 },
  rig: [],
  vol: V.onde(2.2),
  retard: (i, a, b) => cl((i % 90) / 90),
  eclat: X.souffle(5),
  repos: (i, t, o) => {
    const L = 100,
      c = i % L,
      r = floor(i / L),
      x = (c - 49.5) * 0.3,
      z = (r - 23.5) * 0.3
    const y = sin(x * 0.5 - t * 1.6) * 0.5 + sin(z * 0.6 + t * 1.1) * 0.35 + sin(t * 0.6) * 0.5
    poser(o, x, 2.6 + y, z, 0.31, lain[tapis(x, z, 15, 7.1)], 0.95)
    o.rx = -PI / 2 + cos(z * 0.6 + t * 1.1) * 0.2
    o.ry = -cos(x * 0.5 - t * 1.6) * 0.25
  },
  draps: [
    [S.pente({ i: 0.7 }), 7.8, 5.8, 0.97],
    [S.vague({ a: 1.2, f: 4, v: 2.6 }), 7.8, 4.9, 0.97],
    [
      (u, v, w, h, t, q) => {
        const y = sin(u * 4 - t * 1.8) * 0.5
        q.x = u * w
        q.z = -v * h * 0.8
        q.y = v * h * 0.45 + y
        q.rx = -1
      },
      7.8,
      5.8,
      0.97,
    ],
  ],
  chiffre: S.pente({ i: 0.5 }),
  mises: ['droite', 'gauche', 'bas'],
  style: CAM.plongee(23),
  place: (r, n) => [-8.2, 0.32, -5.9 + r * 0.53],
  tas: (j, o) => {
    o.x += 0.4 + floor(j / 1) * 0.33
    o.rx = -PI / 2
  },
  unite: 0.42,
  etiq: [-1, 0.1, 0],
  etiqC: 'gauche',
  arrive: [0, 5, 0],
  ancres: { 8: [0, 0, 0], 12: [0, 5, 0], 4: [0, 6.4, 0] },
  cam: {
    8: [
      [0, 1.2, 21.5, 0.05, 0, 0],
      [0, 1.2, 21.5, 0.05, 0, 0],
    ],
    12: [0.3, 0.22, 21, 0.4, 0, 0],
    4: [
      [0.2, 0.4, 24, 0.3, 0, 0],
      [0, 0.12, 19, 0.3, 0, 0],
      [0, 0.16, 22, 0.15, 0, 0],
    ],
  },
  hTop: 24,
  pTop: 28,
  petit8: 1,
  vj: 0,
  vide8: 1,
  chemin: (p) => [-7 + p * 15, 3 + p * 7.6 + sin(p * 9) * 1.1, 3 - p * 6],
  base: [0, 6, 0],
  suivre: 0.8,
  drapPod: S.pente({ i: 0.9 }),
  groupe: G.rangs(5, 3.9, 4, 8.7, 1.4),
  autour: AU.fleur(0.36, 0.8, { k: 4, r: 4, l: 4.6 }),
  entree: (p) => ({ x: (1 - p) * 16, y: sin(p * 7) * (1 - p) * 3 }),
  decor(K) {
    const ro = K.m('#6a3f30', { rough: 1 }),
      g = K.plan(200, 120, 90, 60)
    g.rotateX(-PI / 2)
    const p = g.attributes.position,
      st = ['#8a3f30', '#c98a5a', '#5a2a34', '#e0b48a', '#7a4a6a'].map((c3) => new THREE.Color(c3)),
      c = new Float32Array(p.count * 3)
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i),
        z = p.getZ(i),
        y = 3.4 * bruit(x * 0.07, z * 0.09) + 1.6 * bruit(x * 0.17, z * 0.14)
      p.setY(i, y)
      const q = st[((floor((y + x * 0.05) * 1.6) % 5) + 5) % 5]
      c.set([q.r, q.g, q.b], i * 3)
    }
    g.setAttribute('color', new THREE.BufferAttribute(c, 3))
    g.computeVertexNormals()
    const m = K.m('#fff', { rough: 1 })
    m.vertexColors = true
    const co = K.mets(g, m, 0, -9, -30)
    const pi = K.m('#d8b48a', { rough: 0.95 }),
      vil = K.grp(0, -9, -34)
    for (let i = 0; i < 16; i++) {
      const h = 3 + ((i * 5) % 4) * 1.3,
        x = (i - 7.5) * 4.6
      K.mets(K.cube(3.8, h + 5, 3.8), pi, x, h / 2, (i % 3) * 2, [0, 0, 0], 1, vil)
      K.mets(K.boule(1.7, 20), K.m(i % 2 ? '#3a7a8a' : '#c89a5a', { rough: 0.5, metal: 0.4 }), x, h + 2.5, (i % 3) * 2, [0, 0, 0], [1, 0.8, 1], vil)
      K.halo('#ffc070', x, h * 0.5, (i % 3) * 2 + 2.2, 2.6, 0.8, vil)
    }
    K.mets(K.cyl(2.6, 3, 16, 26), pi, 15, 6, -6, [0, 0, 0], 1, vil)
    K.mets(K.cube(1.6, 16, 5), pi, 17.4, 6, -6, [0, 0, 0], 1, vil)
    const fr = K.semis(K.cyl(0.045, 0.06, 1.1, 5), K.m('#f0dcb0', { rough: 1 }), 96, (i) => [0, 0, 0]),
      cam = K.semis(K.cube(0.02, 0.02, 2), K.lum('#ffe6c0', 0.5), 60, (i) => [0, 0, 0])
    return (t, mo) => {
      const v = mo === 2 || mo === 4
      fr.visible = v
      if (v)
        fr.poser((i) => {
          const s = i % 2 ? 1 : -1,
            z = (floor(i / 2) - 23.5) * 0.3,
            x = s * 15.4
          return [x, 2.6 + sin(x * 0.5 - t * 1.6) * 0.5 + sin(z * 0.6 + t * 1.1) * 0.35 + sin(t * 0.6) * 0.5, z, 0, 0, PI / 2 + sin(t * 3 + i) * 0.3]
        })
      co.visible = vil.visible = mo !== 8
      vil.position.x = -((t * 0.7) % 12) + 6
      cam.poser((i) => [(R1[i] - 0.5) * 40, R2[i] * 14, 14 - ((R3[i] * 50 + t * 16) % 50)])
    }
  },
})
