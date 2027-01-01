import { rvb, THREE, pow, abs, sin, PI, R1, cos, TAU, R2, R3, R4, pas } from '../outils.js'
import { monde, V, X, poser, S, CAM, T, G, AU, LI } from './formes.js'
const bronze = [rvb('#e0a04a'), rvb('#a8642a'), rvb('#ffd27a')]
export const MONDE = monde({
  nom: 'La nuit des Kukeri',
  pal: ['#0a0406', '#3a0d08', '#ff7a1c', '#c81e2b'],
  brume: '#1c0806',
  densite: 0.016,
  env: 0.55,
  halo: 0.75,
  typo: { f: 'Metamorphous', t: ['#fff0c8', '#ffb347', '#a8431a'], an: 'chute', c3: '#ffd9a0' },
  or: ['#ffd888', '#c9752c'],
  ciel: `float h=p.y;vec3 s=mix(vec3(.34,.07,.02),vec3(.012,.006,.016),smoothstep(-.05,.45,h));float n=fbm(vec2(u.x*4.,h*5.-t*.12));s+=vec3(.5,.13,.03)*pow(n,3.)*smoothstep(.7,.0,h)*(.6+e);vec2 g=vec2(u.x*30.,u.y*30.-t*1.6);s+=vec3(1.6,.6,.12)*etoiles(g+vec2(sin(t+g.y*.3),0.),.05)*smoothstep(.9,.1,h);return s;`,
  geo: () =>
    new THREE.LatheGeometry(
      [
        [0, 0.5],
        [0.12, 0.5],
        [0.16, 0.42],
        [0.26, 0.34],
        [0.32, 0.05],
        [0.36, -0.3],
        [0.46, -0.46],
        [0.4, -0.46],
        [0.3, -0.3],
        [0, -0.2],
      ].map((p) => new THREE.Vector2(...p)),
      14,
    ),
  mat: { metal: 1, rough: 0.24, lueur: 0.2, env: 2.4, double: true },
  voile: 0.62,
  N: 3e3,
  taille: 1.05,
  cadre: { f: (a) => 1 + 0.13 * pow(abs(sin(a * 9)), 3), n: 220, c: '#7a4a24', metal: 0.2, rough: 0.8, e: 0.14, p: 0.3 },
  sol: { miroir: 0.3, c: '#120805', motif: 'b+=vec3(.5,.14,.03)*exp(-length(m.xz-vec2(0.,-2.))*.13)*(.5+.5*n2(m.xz*.6+t*.8));b*=.5+fbm(m.xz*3.);' },
  rig: [-12, -5, 5, 12].map((x, k) => ({ p: [x, 0, -9], r: [PI + (k % 2 ? 0.25 : -0.05), x * 0.03], bal: 0.2, l: 26, w: 3.2, i: 0.42, c: k % 2 ? '#ff5a14' : '#ffae42' })),
  vol: V.arc(5, 2),
  retard: (i, a) => a[i],
  eclat: X.saute(5),
  repos: (i, t, o) => {
    const l = i % 7,
      u = (i - l) / 3e3,
      x = (u * 2 - 1) * 20,
      k = bronze[i % 3]
    poser(o, x, 13.2 - l * 0.1 - (1 - pow(((u * 5) % 1) * 2 - 1, 2)) * 3 - (l % 3) * 0.75, -5 - l * 0.9, 0.62 + R1[i] * 0.3, k)
    o.rz = sin(t * 5 + u * 30 + l) * 0.35
    o.rx = cos(t * 4.4 + u * 24) * 0.2
  },
  draps: [
    [S.vague({ a: 0.8, f: 4 }), 7.2, 4.6],
    [S.tambour({ k: 1.5, tour: 0 }), 9, 4.2, 0.9],
    [S.etages({ n: 6, a: 0.8 }), 7.2, 4.8],
  ],
  chiffre: S.etages({ n: 7, a: 0.25 }),
  mises: ['gauche', 'bas', 'droite'],
  style: CAM.epaule(21),
  place: (r, n) => {
    const a = PI / 2 + (r / n) * TAU * 1
    return [cos(a) * 14.5, 1.2, sin(a) * 6.4]
  },
  tas: T.anneaux(0.42, 8),
  unite: 0.42,
  etiq: [0, -0.75, 0.6],
  ancres: { 8: [0, 2.4, 0] },
  cam: {
    8: [
      [0, 0.62, 27, 0.1, 0, 0],
      [0, 0.52, 25, 0.1, 0, 0],
    ],
  },
  chemin: (p, k) => {
    const a = -PI * 0.9 + p * TAU * 1.05
    return [sin(a) * 6.5, 1.5 + p * 11, cos(a) * 3.6 + 1]
  },
  base: [0, 6, 0],
  podium: [
    [0, 7.6, 1, 2.6],
    [-6.6, 5, 1.4, 2.2],
    [6.6, 4.4, 1.4, 2.2],
  ],
  groupe: G.cercle(4.1, 6.3, 1.25),
  mur: G.deuxCotes(10, 4, 3.6, 1.2),
  autour: AU.soleil(0.42, 0.55, { k: 22, l: 6 }),
  lien: LI.guirlande(0.5, 0.7),
  entree: (p) => ({ y: (1 - p) * 8, rz: (1 - p) * 2 }),
  decor(K) {
    const poil = new THREE.ConeGeometry(0.09, 1.5, 5),
      bois = K.m('#5b2f16', { rough: 0.7 }),
      rouge = K.m('#a3161c', { rough: 0.5 }),
      blanc = K.m('#e9dcc0', { rough: 0.6 }),
      masques = [],
      yeux = []
    const masque = (x, y, z, s, c, cor) => {
      const g = K.grp(x, y, z)
      g.scale.setScalar(s)
      K.semis(
        poil,
        K.m(c, { rough: 1 }),
        900,
        (i) => {
          const a = R1[i] * TAU,
            b = R2[i],
            r = 2.2 + b * 1.2
          return [cos(a) * r, sin(a) * r * 1.25 - b * 0.8, -b * 1.6 - 0.3, 0, 0, a - PI / 2 + (R3[i] - 0.5) * 0.6, 1.2 + R4[i], 1 + R4[i], 1]
        },
        g,
      )
      K.mets(K.boule(2.1), bois, 0, 0, -0.6, [0, 0, 0], [1, 1.3, 0.55], g)
      K.mets(new THREE.ConeGeometry(0.5, 1.9, 4), rouge, 0, -0.1, 0.8, [0.35, 0.8, 0], 1, g)
      for (const c22 of [-1, 1]) {
        K.mets(K.tore(0.55, 0.14), blanc, c22 * 0.92, 0.75, 0.5, [0, 0, 0], 1, g)
        yeux.push(K.mets(K.boule(0.4), K.lum('#ff5a10', 2), c22 * 0.92, 0.75, 0.38, [0, 0, 0], 1, g))
        K.mets(
          K.tube(
            [
              [c22 * 1, 2.1, -0.3],
              [c22 * 2.4, 3.4, 0],
              [c22 * 3.3, 5, 0.6],
              [c22 * (2.4 + cor), 6.6, 1.2],
            ],
            0.34,
          ),
          blanc,
          0,
          0,
          0,
          [0, 0, 0],
          1,
          g,
        )
      }
      K.semis(new THREE.ConeGeometry(0.16, 0.55, 6), blanc, 9, (i) => [(i - 4) * 0.3, -1.35 - abs(i - 4) * -0.05, 0.66, PI, 0, 0], g)
      K.mets(K.cube(2.8, 0.28, 0.2), rouge, 0, -1.1, 0.62, [0, 0, 0], 1, g)
      masques.push(g)
    }
    masque(0, 8.4, -12, 1.55, '#2a1a12', 1.2)
    masque(-12.5, 6, -10.5, 1.05, '#d8c9a8', 0.2)
    masque(12.5, 6, -10.5, 1.05, '#6e1412', 0.4)
    const feu2 = [],
      buches = K.m('#1d0f08', { em: '#ff4a08', emI: 0.25 })
    for (const [x, z, s] of [
      [-15.5, 1, 1],
      [15.5, 1, 1],
      [-8, -7, 0.8],
      [8, -7, 0.8],
    ]) {
      K.semis(K.cyl(0.16, 0.2, 2.4, 8), buches, 7, (i) => [x + cos(i * 0.9) * 0.5 * s, 0.8 * s, z + sin(i * 0.9) * 0.5 * s, 0.4 * sin(i), 0, 0.4 * cos(i), s])
      feu2.push([K.halo('#ff6a1a', x, 2 * s, z, 9 * s, 1.1), x, z, s])
    }
    const fl = K.semis(new THREE.ConeGeometry(0.35, 1.6, 6), K.lum('#ff7a1a', 1.7, { alpha: 0.55, add: true }), 220, (i) => [0, 0, 0])
    K.foule(130, -24, 24, 11.5, 15, -0.6, '#050203')
    return (t, m, E) => {
      fl.poser((i) => {
        const f = feu2[i % 4],
          k = (R1[i] + t * (0.7 + R2[i] * 0.5)) % 1
        return [f[1] + (R3[i] - 0.5) * 1.7 * (1 - k) * f[3] + sin(t * 5 + i) * 0.15, k * 4.6 * f[3], f[2] + (R4[i] - 0.5) * 1.2 * (1 - k), 0, i, 0, (1 - k) * 1.1 * f[3]]
      })
      feu2.forEach((f, i) => f[0].material.color.set('#ff6a1a').multiplyScalar(0.55 + 0.3 * sin(t * 6 + i * 2) + E.e * 0.3))
      masques.forEach((g, i) => {
        g.rotation.z = sin(t * 1.6 + i * 2) * 0.07 * (0.6 + E.e)
        g.rotation.y = sin(t * 0.8 + i) * 0.15
        g.position.y = [8.4, 6, 6][i] + abs(sin(t * 2.4 + i)) * 0.35 * E.e + (m === 13 && i === 0 ? pas(t, 0.2, 1.4) * 9 : 0)
      })
      const c = m === 7 && E.ev >= 2 && E.ev < 5 ? 3 : 1.2 + E.e
      yeux.forEach((y) => y.material.color.set('#ff5a10').multiplyScalar(c * (m === 5 && E.ev === 0 ? 0.6 : 1)))
    }
  },
})
