import { THREE, PI, TAU, sin, cos, abs, floor, max, pow, mix, pas, rvb, R1, R2, R3 } from '../outils.js'
import { monde, S, V, X, AU, G, LI, CAM, poser } from './formes.js'
const lai = [rvb('#f2cf8a'), rvb('#d79a3e'), rvb('#c9d3de')]
/** Une roue dentée de rayon `r`, à `n` dents, percée de `b` bras. */
const roue = (K, r, n, e = 0.4, b = 5) => K.extr((s) => {
  const h = r * 0.1
  for (let i = 0; i <= n * 4; i++) { const a = (i / (n * 4)) * TAU, q = i % 4 === 1 || i % 4 === 2 ? r + h : r; s[i ? 'lineTo' : 'moveTo'](cos(a) * q, sin(a) * q) }
  for (let k = 0; k < b; k++) {
    const p = new THREE.Path(), a0 = (k / b) * TAU + 0.14, a1 = ((k + 1) / b) * TAU - 0.14
    p.absarc(0, 0, r * 0.8, a0, a1, false); p.absarc(0, 0, r * 0.3, a1 - 0.1, a0 + 0.1, true); p.closePath(); s.holes.push(p)
  }
}, e, 0.03)
// L'intérieur d'une montre géante : les rouages tournent à leurs vrais rapports, le balancier bat la seconde.
export const MONDE = monde({
  nom: 'L’horloger',
  pal: ['#07090f', '#1d2634', '#ffcf7a', '#6fa8ff'], brume: '#0d121c', densite: 0.01, env: 0.75, halo: 0.55,
  typo: { f: 'Righteous', t: ['#ffffff', '#ffe3a8', '#d09a45'], an: 'machine', c3: '#cfdcf0' },
  or: ['#ffffff', '#9cc4ff'],
  ciel: 'float h=p.y;return mix(vec3(.05,.07,.11),vec3(.008,.01,.018),smoothstep(-.1,.7,h));',
  // un cran : une petite roue pleine
  geo: () => {
    const s = new THREE.Shape()
    for (let i = 0; i < 40; i++) { const a = (i / 40) * TAU, q = i % 4 === 1 || i % 4 === 2 ? 0.48 : 0.38; s[i ? 'lineTo' : 'moveTo'](cos(a) * q, sin(a) * q) }
    const g = new THREE.ExtrudeGeometry(s, { depth: 0.16, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 1 })
    g.translate(0, 0, -0.08)
    return g
  },
  mat: { metal: 0.75, rough: 0.3, lueur: 0.22, env: 1.7 },
  sombre: 0.32,
  N: 3200, serre: 1.18, serreT: 1.2, voile: 0.66, voile8: 0.86,
  cadre: { f: (a) => 1 + (sin(a * 24) > 0 ? 0.07 : 0), n: 240, c: '#e0aa4e', metal: 1, rough: 0.22, e: 0.12, p: 0.22 },
  sol: { miroir: 0.28, c: '#0a0d14', y: -1.5, motif: 'float l=.5+.5*sin(m.x*3.+sin(m.z*.3)*.4);b+=vec3(.05,.07,.1)*l*l;' },
  rig: [-9, 9].map((x) => ({ p: [x, 18, 3], r: [-0.25, -x * 0.03], bal: 0.1, l: 24, w: 3.4, i: 0.3, c: x < 0 ? '#ffd9a0' : '#9fc4ff' })),
  vol: V.mecanique(), retard: (i, a) => floor(a[i] * 8) / 8, eclat: X.onde(1.7),
  // les crans font le tour de trois grandes roues, à l'allure de chacune
  repos: (i, t, o) => {
    const k = i % 3, c = [[0, 6.4, -6.2, 9.2, 0.1], [-13.2, 3.4, -5, 5.2, -0.18], [13.4, 9.6, -5.4, 5.6, -0.165]][k], j = floor(i / 3), r = j % 4, n = floor(c[3] * 7), a = ((floor(j / 4) % n) / n) * TAU + t * c[4]
    poser(o, c[0] + cos(a) * (c[3] - r * 0.46), c[1] + sin(a) * (c[3] - r * 0.46), c[2] + (floor(j / 4 / n) % 3) * 0.16, 0.5, lai[(r + k) % 3], r === 3 ? 0.5 : 0.85)
    o.rz = -a * 3
  },
  draps: [[S.relief({ a: 0.35, f: 0.9, v: 2 }), 7.5, 4.9], [S.marches({ n: 7, p: 0.45 }), 7.4, 4.9], [S.cylindre({ r: 9, creux: true }), 7.5, 4.9]],
  chiffre: S.plat(), mises: ['gauche', 'bas', 'droite'], style: CAM.grue(21),
  // chaque pays est une roue : un point du jury, une dent de plus
  place: (r, n) => { const k = floor(r / 9), m = Math.min(9, n - k * 9); return [((r % 9) - (m - 1) / 2) * 2.9, 11.4 - k * 4.1, 1] },
  tas: (j, o) => { const c = j < 12 ? 0 : j < 32 ? 1 : 2, n = [12, 20, 30][c], a = ((j - [0, 12, 32][c]) / n) * TAU - PI / 2, r = [0.62, 1, 1.36][c]; o.x += cos(a) * r; o.y -= sin(a) * r; o.rz = a },
  unite: 0.46, etiq: [0, 0.14, 0.3], ancres: { 8: [0, 7, 0] }, cam: { 8: [[0, 0.03, 23.5, 0.08, 0, 0], [0, 0.03, 22.5, 0.08, 0, 0]] }, petit8: 1, hTop: 32, pTop: 36, vj: 0.03, pI: 0.45, vide8: 1,
  // la remontée suit un ressort qui se déroule
  chemin: (p) => { const a = -PI * 0.75 + p * TAU * 0.85, r = 3 + p * 3.4; return [cos(a) * r * 1.1, 6 + sin(a) * r, 1.4 - p * 2] },
  base: [0, 6.2, 0], groupe: G.cercle(4.2, 6.3, 1.25), autour: AU.soleil(0.5, 0.55, { k: 24, l: 4, r: 4.1, v: 0.3 }), lien: LI.helice(0.5, 0.6),
  entree: (p) => ({ rz: -(1 - p) * TAU, z: -(1 - p) * 6 }),
  decor(K) {
    const lt = K.m('#d6a44e', { metal: 1, rough: 0.24 }), ac = K.m('#b9c4d2', { metal: 1, rough: 0.2 }), bleu = K.m('#1d48c8', { metal: 1, rough: 0.18, em: '#0a1c66', emI: 0.4 }), rubis = K.m('#e0123c', { rough: 0.1, em: '#a00a2a', emI: 0.7 })
    const cotes = K.tex(512, 512, (x) => { for (let i = 0; i < 16; i++) { const g = x.createLinearGradient(i * 32, 0, i * 32 + 32, 0); g.addColorStop(0, '#39424f'); g.addColorStop(0.5, '#a5b2c2'); g.addColorStop(1, '#39424f'); x.fillStyle = g; x.fillRect(i * 32, 0, 32, 512) } }, [5, 3])
    K.mets(K.plan(70, 44), K.m('#8a97a8', { metal: 0.9, rough: 0.34, map: cotes }), 0, 8, -15, [0, 0, 0.35])
    // [x, y, z, rayon, dents, vitesse, matière]
    const R = [[0, 6.4, -7, 9.6, 72, 0.1, lt], [-13.2, 3.4, -5.8, 5.5, 42, -0.18, ac], [13.4, 9.6, -6.2, 5.9, 44, -0.165, lt], [-15.5, 14, -8.5, 6, 46, 0.16, lt], [15.5, -0.5, -8, 5.2, 40, 0.185, ac], [0, 17.5, -10, 5, 38, -0.2, ac]].map(([x, y, z, r, n, v, m]) => { const g = K.mets(roue(K, r, n), m, x, y, z); K.mets(K.cyl(r * 0.16, r * 0.16, 0.9, 28), ac, x, y, z + 0.4, [PI / 2, 0, 0]); K.mets(K.boule(r * 0.08, 18), rubis, x, y, z + 0.9); g.v = v; return g })
    // les ponts, leurs vis bleues et leurs rubis
    for (const c of [-1, 1]) {
      K.mets(K.cube(9, 2, 0.7), ac, c * 17, 7.2, -3.4, [0, 0, c * 0.5]); K.mets(K.cube(7.4, 1.5, 0.5), lt, c * 16.5, 0.6, -3, [0, 0, -c * 0.3])
      for (const [x, y] of [[c * 14.4, 5.9], [c * 19, 8.5], [c * 14.6, 1.1]]) { K.mets(K.cyl(0.5, 0.5, 0.4, 24), bleu, x, y, -2.8, [PI / 2, 0, 0]); K.mets(K.cube(0.8, 0.12, 0.1), K.m('#050a20'), x, y, -2.56, [0, 0, x]) }
    }
    // le balancier et son spiral
    const ba = K.grp(-7.6, 15.2, -4.6)
    K.mets(K.tore(3, 0.24, 70), lt, 0, 0, 0, [0, 0, 0], 1, ba); K.mets(K.cube(6, 0.3, 0.2), lt, 0, 0, 0, [0, 0, 0], 1, ba)
    K.semis(K.cyl(0.18, 0.18, 0.5, 12), lt, 14, (i) => [cos((i / 14) * TAU) * 3.25, sin((i / 14) * TAU) * 3.25, 0, 0, 0, (i / 14) * TAU + PI / 2], ba)
    const sp = K.mets(K.tube(Array.from({ length: 130 }, (_, i) => { const a = (i / 130) * TAU * 6, r = 0.3 + (i / 130) * 1.9; return [cos(a) * r, sin(a) * r, 0.3] }), 0.035, 500), bleu, -7.6, 15.2, -4.6)
    const po = K.semis(K.boule(0.05, 6), K.lum('#ffe2a8', 1.3), 160, () => [0, 0, 0]), h = K.halo('#ffc870', 0, 6.4, -6, 26, 0.35)
    return (t, m, E) => {
      // la trotteuse : un tic par demi-seconde, puis un petit rebond
      const s = floor(t * 2) / 2 + pas(t * 2 - floor(t * 2), 0, 0.3) / 2
      R.forEach((g) => { g.rotation.z = mix(t, s, 0.6) * g.v })
      ba.rotation.z = sin(t * PI * 2) * 1.5; sp.scale.setScalar(1 + 0.05 * sin(t * PI * 2)); sp.rotation.z = sin(t * PI * 2) * 0.5
      h.material.color.set('#ffc870').multiplyScalar(0.16 + E.e * 0.3)
      po.poser((i) => [(R1[i] - 0.5) * 34 + sin(t * 0.3 + i) * 0.6, (((R2[i] * 18 + t * 0.16) % 18) + 18) % 18 - 1, 6 - R3[i] * 14, 0, 0, 0, 0.4 + 0.8 * pow(abs(sin(t * 0.8 + i)), 3)])
    }
  },
})
