import { rvb, THREE, R1, TAU, R3, R2, cos, sin, pow, R4, floor, min, sqrt, PI } from '../outils.js'
import { monde, V, X, poser, S, CAM, G, AU } from './formes.js'
const eti = ['#ffd27a', '#7ad8ff', '#c79bff', '#fff6d8'].map(rvb)
export const MONDE = monde({
  nom: 'L’école de magie',
  pal: ['#06050f', '#1a1236', '#ffc061', '#8f6bff'],
  brume: '#0c0a1c',
  densite: 0.015,
  env: 0.25,
  halo: 1.25,
  cleI: 0.5,
  contreI: 1.4,
  typo: { f: 'Almendra SC', t: ['#fff4cf', '#ffd06a', '#b97a2a'], an: 'lettres', lueur: 'rgba(255,190,90,.5)', c3: '#dcc8ff' },
  or: ['#ffe3a0', '#a98bff'],
  ciel: `float h=p.y;vec3 s=mix(vec3(.05,.035,.10),vec3(.008,.008,.03),smoothstep(0.,.6,h));float n=fbm(u*3.+vec2(t*.03,0.));s+=vec3(.10,.07,.22)*smoothstep(.45,.8,n);s+=vec3(1.,.9,.7)*etoiles(u*34.,.10)*(.5+.5*sin(t*2.+u.x*40.));return s;`,
  geo: () => new THREE.OctahedronGeometry(0.44, 0),
  mat: { rough: 0.3, lueur: 1.5, env: 0.5, facettes: true },
  N: 4200,
  serre: 1,
  cadre: { f: (a) => 1, ly: 1.2, lx: 0.92, n: 90, c: '#a87a34', metal: 1, rough: 0.35, e: 0.16, p: 0.22 },
  sol: { miroir: 0.5, onde: 0.08, c: '#0d0a14', motif: 'vec2 g=m.xz*.5;g.x+=.5*mod(floor(g.y),2.);vec2 f=abs(fract(g)-.5);b*=mix(1.4,.3,smoothstep(.44,.5,max(f.x,f.y)))*(.6+.7*h1(floor(g)));' },
  rig: [-9, 9].map((x, k) => ({ p: [x, 20, -16], r: [-0.5, -x * 0.03], bal: 0.1, l: 34, w: 5, i: 0.3, c: k ? '#8f6bff' : '#6a8dff' })),
  vol: V.tourbillon(5.5, 1.5),
  retard: (i, a, b, c) => c[i],
  eclat: X.spirale(8),
  repos: (i, t, o) => {
    const k = i % 5,
      a = R1[i] * TAU + t * (0.12 + R3[i] * 0.2),
      r = 5 + R2[i] * 13
    poser(o, cos(a) * r, 1 + R3[i] * 14 + sin(t * 0.7 + i) * 0.6, sin(a) * r * 0.7 - 6, 0.07 + pow(R4[i], 5) * 0.3, eti[k % 4], 0.6 + 0.6 * sin(t * 3 + i))
  },
  draps: [
    [S.dome({ la: 1.05, lb: 0.7, r: 7 }), 7.2, 4.8],
    [S.cylindre({ r: 9, creux: true }), 7.2, 4.8],
    [S.relief({ a: 0.8, f: 1, v: 2 }), 7.4, 4.8],
  ],
  chiffre: S.relief({ a: 0.4, f: 1.2, v: 2 }),
  mises: ['bas', 'gauche', 'droite'],
  style: CAM.orbite(22),
  place: (r, n) => {
    const k = floor(r / 9),
      c = r % 9,
      m = min(9, n - k * 9)
    return [(c - (m - 1) / 2) * 3.45, 11.2 - k * 4.1, -2]
  },
  tas: (j, o) => {
    const a = j * 2.4,
      k = floor(j / 9),
      r = 0.62 * sqrt(((j % 9) + 0.5) / 9)
    o.x += cos(a) * r
    o.z += sin(a) * r
    o.y += 0.3 + k * 0.3
  },
  unite: 0.33,
  etiq: [0, -0.35, 1.1],
  ancres: { 8: [0, 7.6, 0] },
  cam: {
    8: [
      [0, 0.04, 23.5, 0.08, 0, 0],
      [0, 0.04, 24, 0.05, 0, 0],
    ],
  },
  voile: 0.45,
  pTop: 40,
  hTop: 38,
  vj: 0.03,
  vide8: 1,
  chemin: (p) => {
    const a = -1.9 + p * 5
    return [sin(a) * 6.4 + 0.6, 1.8 + p * 10.6, cos(a) * 3.4 - 1]
  },
  base: [0, 6, 0],
  groupe: G.quinconce(2.35, 6.4, 2.2, 1.25),
  autour: AU.fleur(0.26, 0.75, { k: 6, r: 4, l: 5 }),
  entree: (p, l) => ({ x: sin(p * 6) * (1 - p) * 9, y: (1 - p) * 6, rz: (1 - p) * 3 }),
  decor(K) {
    const pi = K.m('#4b4458', { rough: 0.95 }),
      bo = K.m('#3c2416', { rough: 0.8 }),
      or = K.m('#c9963e', { metal: 1, rough: 0.35 })
    for (const c of [-1, 1])
      for (let i = 0; i < 5; i++) {
        const g = K.grp(c * 14.5, 0, 6 - i * 7)
        K.mets(K.cyl(0.9, 1.1, 14, 8), pi, 0, 7, 0, [0, 0, 0], 1, g)
        K.mets(K.cyl(1.4, 1, 1, 8), pi, 0, 14, 0, [0, 0, 0], 1, g)
      }
    for (let i = 0; i < 5; i++)
      for (const c of [-1, 1])
        K.mets(
          K.tube(
            [
              [c * 14.5, 14, 6 - i * 7],
              [c * 12, 18, 6 - i * 7],
              [c * 7, 21.4, 6 - i * 7],
              [0, 24, 6 - i * 7],
            ],
            0.45,
            24,
          ),
          pi,
        )
    const vit = K.tex(256, 640, (x, l, h) => {
      x.fillStyle = '#05040a'
      x.fillRect(0, 0, l, h)
      const cs = ['#3b5bff', '#8f4bff', '#ffb03a', '#1fa8a0', '#d23c6a']
      for (let i = 0; i < 260; i++) {
        x.fillStyle = cs[i % 5]
        x.globalAlpha = 0.35 + Math.random() * 0.6
        x.beginPath()
        const a = Math.random() * l,
          b = Math.random() * h,
          s = 10 + Math.random() * 26
        x.moveTo(a, b - s)
        x.lineTo(a + s * 0.8, b)
        x.lineTo(a, b + s)
        x.lineTo(a - s * 0.8, b)
        x.fill()
      }
      x.globalAlpha = 1
      x.strokeStyle = '#020204'
      x.lineWidth = 5
      for (let i = 0; i < 12; i++) {
        x.beginPath()
        x.moveTo(0, i * 58)
        x.lineTo(l, i * 58 + 40)
        x.moveTo(l, i * 58)
        x.lineTo(0, i * 58 + 40)
        x.stroke()
      }
    })
    for (const x of [-7, 0, 7]) {
      const f = K.extr(
        (s) => {
          s.moveTo(-2.1, 0)
          s.lineTo(-2.1, 9)
          s.quadraticCurveTo(-2, 13, 0, 15)
          s.quadraticCurveTo(2, 13, 2.1, 9)
          s.lineTo(2.1, 0)
        },
        0.05,
        0,
      )
      const uv = f.attributes.uv
      for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) / 4.2 + 0.5, uv.getY(i) / 15)
      K.mets(f, K.lum('#ffffff', 0.55, { map: vit }), x, 4, -25.5)
    }
    K.mets(K.cube(40, 30, 0.5), pi, 0, 14, -26)
    const et = K.grp(0, 0, -2)
    for (let k = 0; k < 3; k++) K.mets(K.cube(32, 0.22, 2), bo, 0, 11.1 - k * 4.1, 0, [0, 0, 0], 1, et)
    const fio = K.semis(
      K.tour(
        [
          [0, 0],
          [0.75, 0],
          [0.85, 0.3],
          [0.82, 1.7],
          [0.35, 2.3],
          [0.3, 2.8],
          [0.42, 2.9],
        ],
        20,
      ),
      new THREE.MeshPhysicalMaterial({ color: '#cfe6ff', transparent: true, opacity: 0.2, roughness: 0.05, metalness: 0, envMapIntensity: 2.5, side: THREE.DoubleSide, depthWrite: false }),
      26,
      (i) => {
        const p = MONDE.place(i, 26)
        return [p[0], p[1] - 0.02, p[2]]
      },
      et,
    )
    et.children.forEach((c) => {
      if (!c.isInstancedMesh) c.position.y -= 0
    })
    fio.position.z = 2
    const cha = K.grp(0, 0, 1)
    K.mets(
      K.tour(
        [
          [0, 0.3],
          [2, 0.5],
          [2.9, 1.6],
          [2.8, 2.9],
          [2.4, 3.4],
          [2.7, 3.6],
        ],
        40,
      ),
      K.m('#15141a', { metal: 0.8, rough: 0.4 }),
      0,
      0,
      0,
      [0, 0, 0],
      1,
      cha,
    )
    K.mets(new THREE.CircleGeometry(2.4, 40), K.lum('#9b6bff', 1.7), 0, 3.2, 0, [-PI / 2, 0, 0], 1, cha)
    const h1 = K.halo('#8f5bff', 0, 4, 0, 9, 0.7, cha)
    const bg = K.semis(K.cyl(0.09, 0.09, 0.75, 8), K.m('#f4ead0', { em: '#ffcf8a', emI: 0.3 }), 70, (i) => [0, 0, 0]),
      fl = K.semis(K.boule(0.11, 8), K.lum('#ffd27a', 3), 70, (i) => [0, 0, 0])
    return (t, m, E) => {
      et.visible = m === 8
      cha.visible = m === 2 || m === 13 || m === 4
      h1.material.color.set('#8f5bff').multiplyScalar(0.4 + E.e * 0.5)
      const f = (i) => [(R1[i] - 0.5) * 25, 11 + R2[i] * 6 + sin(t * 0.8 + i) * 0.3, 4 - R3[i] * 24]
      bg.poser(f)
      fl.poser((i) => {
        const v = f(i)
        return [v[0], v[1] + 0.5, v[2], 0, 0, 0, 1, 1.6 + 0.3 * sin(t * 9 + i), 1]
      })
    }
  },
})
