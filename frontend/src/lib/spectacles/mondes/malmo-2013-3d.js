import { rvb, THREE, sin, TAU, cos, PI, cl, floor, min, pas, abs, R1, R2, R3 } from '../outils.js'
import { monde, V, X, poser, S, CAM, T, G, AU } from './formes.js'
const gla = ['#e6f8ff', '#9fdcff', '#5fb0f0', '#d8c4ff'].map(rvb)
export const MONDE = monde({
  nom: 'L’hôtel de glace',
  pal: ['#030a18', '#0f3a66', '#7fe0ff', '#c77dff'],
  brume: '#05142a',
  densite: 0.012,
  env: 0.4,
  halo: 0.55,
  cleI: 0.45,
  pI: 0.55,
  cle: '#d8f0ff',
  typo: { f: 'Syncopate', g: 700, t: ['#ffffff', '#d8f6ff', '#7fd0ff'], an: 'zoom', lueur: 'rgba(120,210,255,.6)', c3: '#e6d4ff' },
  or: ['#ffffff', '#7fd8ff'],
  ciel: `float h=p.y;return mix(vec3(.02,.07,.14),vec3(.004,.012,.03),smoothstep(0.,.6,h));`,
  geo: () => {
    const g = new THREE.BoxGeometry(0.9, 0.9, 0.9, 2, 2, 2),
      p = g.attributes.position
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i),
        y = p.getY(i),
        z = p.getZ(i),
        k = 1 + 0.09 * sin(x * 9 + y * 7 + z * 5)
      p.setXYZ(i, x * k, y * k, z * k)
    }
    g.computeVertexNormals()
    return g
  },
  mat: { rough: 0.06, metal: 0.05, lueur: 0.3, env: 1.2, vernis: 1, alpha: 0.9, facettes: true },
  N: 3e3,
  serre: 1.04,
  serreT: 1.05,
  cadre: {
    f: (a) => {
      const k = TAU / 8
      return 0.95 / cos((((a % k) + k) % k) - k / 2)
    },
    c: '#bfeaff',
    metal: 0.1,
    rough: 0.05,
    e: 0.16,
    p: 0.5,
    em: '#2a8ad0',
    emI: 0.15,
  },
  sol: { miroir: 0.9, onde: 0.06, c: '#04101e', motif: 'float g=fbm(m.xz*.7);float c=smoothstep(.02,.0,abs(fbm(m.xz*.9+3.)-.5));b+=vec3(.03,.09,.14)*g+vec3(.12,.24,.32)*c*.5;' },
  rig: [-6, -2, 2, 6].map((x, k) => ({ p: [x * 1.6, 0.1, -11], r: [PI + 0.12, x * 0.04], bal: 0.1, l: 22, w: 3, i: 0.4, c: k % 2 ? '#c77dff' : '#4fc8ff' })),
  vol: V.pousse(),
  retard: (i, a, b) => cl(((i % 53) / 53) * 0.6 + a[i] * 0.4),
  eclat: X.onde(1.8),
  // des piles de blocs qui dessinent la nef
  repos: (i, t, o) => {
    const c = i % 2 ? 1 : -1,
      k = floor(i / 2) % 7,
      j = floor(i / 14),
      r = floor(j / 4),
      q = j % 4
    const x = c * (10.4 + (q % 2) * 1.02),
      z = 6 - k * 5 + floor(q / 2) * 1.02,
      H = 8 + ((k * 5) % 4)
    const p = 0.7 + 0.5 * sin(t * 0.8 + k + r * 0.3)
    poser(o, x, 0.5 + r * 1, z, r < H ? 1 : 0, gla[(k + (c > 0 ? 1 : 0)) % 4], p * 0.55)
  },
  draps: [
    [S.plat(), 7.4, 4.9],
    [S.cylindre({ r: 7.5, creux: true }), 7.6, 4.9],
    [S.marches({ n: 6, p: 0.7 }), 7.4, 4.9],
  ],
  chiffre: S.plat(),
  mises: ['bas', 'gauche', 'droite'],
  style: CAM.frontal(20),
  place: (r, n) => {
    const k = floor(r / 9),
      c = r % 9,
      m = min(9, n - k * 9)
    return [(c - (m - 1) / 2) * 2.7, 0.1 + k * 1.6, 5.5 - k * 4.5]
  },
  tas: T.colonne(0.44, 2),
  unite: 0.43,
  etiq: [0, -0.1, 0.9],
  ancres: { 8: [0, 4.4, 0] },
  cam: {
    8: [
      [0, 0.22, 23, 0.06, 0, 0],
      [0, 0.2, 26, 0.04, 0, 0],
    ],
  },
  hTop: 38,
  pTop: 44,
  vide8: 0,
  chemin: (p, k) => {
    const v = p * 6
    return [-5 + p * 6.5, 1.8 + (floor(v) + pas(v - floor(v), 0.3, 0.9)) * 1.6, 4 - p * 9]
  },
  base: [0, 5.6, 0],
  groupe: G.triangle(3.2, 11.2, 1.25),
  autour: AU.cadre(0.7, 0.32, { lx: 4.3, ly: 4.3, e: 1.2 }),
  entree: (p) => ({ y: -(1 - p) * 8, s: 0.6 + 0.4 * p }),
  decor(K) {
    const gl = new THREE.MeshPhysicalMaterial({
        color: '#a8e0ff',
        roughness: 0.08,
        metalness: 0,
        envMapIntensity: 2.4,
        clearcoat: 1,
        transparent: true,
        opacity: 0.42,
        emissive: '#0f5aa0',
        emissiveIntensity: 0.35,
        side: THREE.DoubleSide,
        depthWrite: false,
      }),
      nei3 = K.m('#5f86ac', { rough: 1, em: '#0c3266', emI: 0.35 })
    for (let k = 0; k < 6; k++) {
      const z = 6 - k * 5.4
      K.mets(K.tore(11.8, 0.75, 48, PI), nei3, 0, 2.2, z, [0, 0, 0], [1, 1.06, 1])
    }
    const vo = K.cyl(12.5, 12.5, 42, 48, true)
    K.mets(vo, K.m('#1f3c5c', { rough: 1, double: true, em: '#061c3a', emI: 0.4 }), 0, 2.2, -9, [PI / 2, 0, 0])
    const tr = K.grp(0, 0, -15)
    for (let i = 0; i < 6; i++) K.mets(K.cube(12 - i * 1.5, 0.7, 6 - i * 0.7), gl, 0, 0.35 + i * 0.7, 0, [0, 0, 0], 1, tr)
    K.mets(K.cube(4, 7, 0.8), gl, 0, 7.6, -1.6, [0, 0, 0], 1, tr)
    for (let i = -3; i <= 3; i++) K.mets(new THREE.ConeGeometry(0.42, 5 - abs(i) * 0.8, 6), gl, i * 0.75, 12.6 - abs(i) * 0.5, -1.6, [0, 0, -i * 0.16], 1, tr)
    K.mets(K.cube(4, 1, 3), gl, 0, 4.8, 0, [0, 0, 0], 1, tr)
    const h = [K.halo('#7fe0ff', 0, 7, -17, 18, 0.6), K.halo('#c77dff', 0, 2, -13, 12, 0.5)]
    const lu = K.semis(new THREE.OctahedronGeometry(0.28, 0), K.lum('#cff4ff', 1.5), 60, (i) => {
      const a = i * 1.7,
        r = 0.5 + (i % 12) * 0.16
      return [cos(a) * r, 11 - (i % 12) * 0.32, -4 + sin(a) * r - floor(i / 20) * 5]
    })
    const br = K.semis(K.boule(0.05, 5), K.lum('#e8faff', 1.4), 200, (i) => [0, 0, 0])
    return (t, m, E) => {
      h[0].material.color.set('#7fe0ff').multiplyScalar(0.35 + E.e * 0.6)
      br.poser((i) => [(R1[i] - 0.5) * 22, (R2[i] * 12 - t * 0.25 + 120) % 12, 8 - R3[i] * 26, 0, 0, 0, 0.5 + 0.7 * abs(sin(t * 1.5 + i))])
      tr.visible = m !== 8
    }
  },
})
