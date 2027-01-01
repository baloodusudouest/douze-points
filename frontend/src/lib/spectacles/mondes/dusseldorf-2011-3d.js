import { THREE, PI, TAU, sin, cos, abs, floor, max, min, pow, hypot, rvb, pas, R1, R2, R3, R4 } from '../outils.js'
import { monde, S, V, X, T, AU, G, LI, CAM, poser } from './formes.js'
const gal = [rvb('#ffffff'), rvb('#dfe8ff'), rvb('#fff0d2')]
/** Le chemin de cailloux, du bord de l'écran à la porte de la chaumière. */
const sentier = (u) => [sin(u * 7.5) * (7.5 - u * 4.5) + u * 1.5, 11 - u * 27]
// Un conte à nous : une clairière sous la lune, des cailloux blancs qui brillent et montrent le chemin jusqu'à une fenêtre allumée.
export const MONDE = monde({
  nom: 'Les contes de la forêt',
  pal: ['#050b18', '#12304a', '#9fd0ff', '#ffb45a'], brume: '#0b1c2c', densite: 0.021, env: 0.28, halo: 0.75, cle: '#cfe2ff', cleI: 1.5, cleP: [9, 18, 6], contreI: 1, pI: 0.6,
  typo: { f: 'Grenze Gotisch', g: 700, t: ['#ffffff', '#dcebff', '#9fc4f0'], an: 'flou', lueur: 'rgba(140,190,255,.45)', c3: '#ffdba8' },
  or: ['#ffffff', '#9cc8ff'],
  ciel: 'float h=p.y;vec3 s=mix(vec3(.05,.12,.17),vec3(.006,.014,.045),smoothstep(-.02,.6,h));s+=etoiles(u*34.,.10)*smoothstep(.15,.5,h)*(.5+.5*sin(t*1.5+u.x*40.))*.9;float d=length(vec2(u.x-.5,(h-.52)*1.15));s+=vec3(.95,.97,1.)*smoothstep(.095,.086,d)*(.75+.25*fbm(u*22.));s+=vec3(.25,.42,.66)*exp(-d*4.2)*(.6+.5*e);return s;',
  geo: () => { const g = new THREE.IcosahedronGeometry(0.46, 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = 1 + 0.07 * sin(x * 7 + y * 5) + 0.05 * sin(z * 9 + x * 4); p.setXYZ(i, x * k * 1.06, y * k * 0.84, z * k) } g.computeVertexNormals(); return g },
  mat: { rough: 0.5, lueur: 0.34, env: 0.9, vernis: 0.3 },
  N: 3600, serre: 1.16, serreT: 1.2, voile: 0.5,
  cadre: { f: (a) => 1 + 0.05 * sin(a * 7) + 0.03 * sin(a * 13), n: 200, c: '#4a3220', rough: 0.9, e: 0.16, p: 0.28 },
  sol: { c: '#12241a', y: -0.15, l: 200, p: 160 }, rig: [-8, 3, 11].map((x, k) => ({ p: [x + 5, 20, -9], r: [0.1, 0.28], bal: 0.05, l: 26, w: 3, i: 0.3, c: '#9cc4ff', v: 0.2 + k * 0.05 })),
  vol: V.arc(3.5, 1), retard: (i, a, b) => b[i], eclat: X.saute(4),
  repos: (i, t, o) => {
    const u = R1[i], [x, z] = sentier(u), l = (R2[i] - 0.5) * (1.9 - u), k = pow(max(0, sin(u * 30 - t * 1.6)), 8)
    poser(o, x + l, 0.1 + k * 0.1 + R3[i] * 0.14, z + (R4[i] - 0.5) * 0.9, (0.34 + R3[i] * 0.4) * (1 - u * 0.3), gal[i % 3], 0.55 + k * 1.1)
    o.ry = R4[i] * 6
  },
  draps: [[S.relief({ a: 0.3, f: 0.8, v: 1.4 }), 7.4, 4.9], [S.vague({ a: 0.6, f: 2.6, v: 1.2 }), 7.4, 4.9], [S.cylindre({ r: 9, creux: true }), 7.5, 4.9]],
  chiffre: S.plat(), mises: ['droite', 'bas', 'gauche'], style: CAM.travelling(21),
  // des petits tas de cailloux dans la clairière, trois rangs en demi-cercle
  place: (r, n) => { const k = floor(r / 9), m = min(9, n - k * 9), c = (r % 9) - (m - 1) / 2; return [c * (2.75 + k * 0.35), 0.1, 5.5 - k * 4.6 - abs(c) * 0.12] },
  tas: T.pyramide(0.46), unite: 0.5, etiq: [0, -0.15, 0.9], ancres: { 8: [0, 3.4, 0] }, cam: { 8: [[0, 0.36, 25.5, 0.04, 0, 0], [0, 0.33, 25.5, 0.04, 0, 0]] }, hTop: 38, pTop: 44, vide8: 1,
  chemin: (p) => [-6 + p * 12 + sin(p * 11) * 0.9, 2 + p * 7.4, 5 - p * 9],
  base: [0, 5.6, 0], groupe: G.arc(9, 6.2, 1.3), autour: AU.anneau(0.55, 0.55, { r: 4.5, e: 1.5, v: 0.25 }), lien: LI.arc(0.45, 0.6),
  entree: (p) => ({ z: -(1 - p) * 12, a: p }),
  decor(K) {
    const ecorce = K.tex(64, 256, (x, l, h) => { x.fillStyle = '#3a3a44'; x.fillRect(0, 0, l, h); for (let i = 0; i < 260; i++) { x.fillStyle = i % 2 ? 'rgba(0,0,0,.35)' : 'rgba(150,165,190,.14)'; x.fillRect(R1[i] * l, R2[i] * h, 1 + R3[i] * 3, 12 + R4[i] * 46) } }, [3, 3])
    const tronc = K.m('#8a90a4', { rough: 1, map: ecorce }), noir = K.m('#04090c', { rough: 1 }), mousse = K.m('#1e3d26', { rough: 1 })
    const grand = [[-13, 1, 1.5], [13.5, 2, 1.7], [-16, -7, 1.3], [16.5, -6, 1.2], [-10.5, -13, 1], [11, -15, 1.1], [-20, -15, 1.4], [20, -16, 1.3]]
    for (const [x, z, s] of grand) {
      K.mets(K.tour([[2.1, 0], [1.35, 0.7], [1.05, 2], [0.9, 6], [0.78, 13], [0.7, 26]], 14), tronc, x, -0.2, z, [0, x, 0], [s, 1, s])
      for (let k = 0; k < 5; k++) K.mets(K.tube([[0, 0, 0], [cos(k * 1.9) * 1.8, 1.4, sin(k * 1.9) * 1.4], [cos(k * 1.9) * 4, 1.9, sin(k * 1.9) * 2.6], [cos(k * 1.9) * 5.6, 3.3, sin(k * 1.9) * 3]], 0.16 * s, 24), tronc, x, 8 + k * 2.3, z)
      K.mets(K.boule(1.9, 12), mousse, x, -0.3, z + 0.6, [0, 0, 0], [s * 1.3, 0.35, s])
    }
    // le fond de la forêt : des sapins en ombre, de plus en plus pâles dans la brume
    K.semis(new THREE.ConeGeometry(1.7, 9, 7), K.m('#0a1a1c', { rough: 1 }), 130, (i) => { const c = i % 2 ? 1 : -1; return [c * (7 + R1[i] * 34), 3.6, -20 - R2[i] * 30, 0, R3[i] * 6, 0, 0.9 + R3[i] * 1.2] })
    K.semis(new THREE.ConeGeometry(0.07, 0.8, 4), K.m('#25502f', { rough: 1 }), 1500, (i) => [(R1[i] - 0.5) * 44, 0.15, 12 - R2[i] * 34, (R3[i] - 0.5) * 0.7, 0, (R4[i] - 0.5) * 0.7, 0.6 + R3[i] * 0.8])
    // la chaumière au bout du chemin
    const ch = K.grp(1.8, -0.1, -18), lu = K.lum('#ffb552', 2)
    K.mets(K.cube(6, 3.6, 4), K.m('#7a5a40', { rough: 0.9 }), 0, 1.8, 0, [0, 0, 0], 1, ch); K.mets(new THREE.ConeGeometry(5.2, 4.4, 4), K.m('#3c2a1e', { rough: 1 }), 0, 5.6, 0, [0, PI / 4, 0], [1, 1, 0.8], ch); K.mets(K.cube(0.9, 2.6, 0.9), K.m('#5a4a44', { rough: 1 }), 1.9, 6.6, 0, [0, 0, 0], 1, ch)
    for (const x of [-1.9, 1.9]) { K.mets(K.plan(1.1, 1.2), lu, x, 2, 2.02, [0, 0, 0], 1, ch); K.mets(K.cube(0.08, 1.2, 0.05), noir, x, 2, 2.05, [0, 0, 0], 1, ch); K.mets(K.cube(1.1, 0.08, 0.05), noir, x, 2, 2.05, [0, 0, 0], 1, ch) }
    K.mets(K.cube(1.2, 2.3, 0.1), K.m('#3a1c10', { rough: 0.8 }), 0, 1.15, 2.05, [0, 0, 0], 1, ch)
    const ho = K.halo('#ffae4a', 1.8, 2.4, -15, 11, 0.8), fu = K.semis(K.boule(0.5, 10), K.m('#8fa0b8', { rough: 1, alpha: 0.16 }), 14, () => [0, 0, 0])
    // champignons et lucioles
    const ch2 = [[-7.5, 5], [-6.6, 5.8], [7.2, 4.6], [8.1, 5.6], [-8.6, -2], [8.8, -3]]
    for (const [i, [x, z]] of ch2.entries()) { const s = 0.5 + R1[i] * 0.5; K.mets(K.cyl(0.16, 0.24, 1, 12), K.m('#efe2cc', { rough: 0.8 }), x, 0.35 * s, z, [0, 0, 0.1], s); K.mets(new THREE.SphereGeometry(0.7, 20, 10, 0, TAU, 0, PI / 2), K.m('#c2331f', { rough: 0.45, em: '#5a0a04', emI: 0.5 }), x, 0.8 * s, z, [0, 0, 0.1], [s, s * 0.8, s]) }
    const lc = K.semis(K.boule(0.07, 6), K.lum('#ffe27a', 2.2), 110, () => [0, 0, 0])
    // des yeux qui clignent entre les troncs
    const yeux = [[-9.2, 5.2, -8], [9.6, 7.4, -9], [-17, 4, -11], [14.2, 3.6, -11]].map(([x, y, z]) => { const g = K.grp(x, y, z); for (const c of [-1, 1]) K.mets(K.boule(0.2, 12), K.lum('#ffd25a', 1.7), c * 0.34, 0, 0, [0, 0, 0], 1, g); return g })
    return (t, m, E) => {
      ho.material.color.set('#ffae4a').multiplyScalar(0.45 + E.e * 0.35 + 0.06 * sin(t * 7) + (m === 13 ? 0.5 : 0))
      fu.poser((i) => { const u = (((i / 14 + t * 0.05) % 1) + 1) % 1; return [3.7 + sin(u * 5 + t * 0.3) * u * 1.6, 8 + u * 7, -18, 0, 0, 0, 0.6 + u * 2.2] })
      lc.poser((i) => [(R1[i] - 0.5) * 30 + sin(t * 0.5 + i) * 1.2, 0.8 + R2[i] * 8 + sin(t * 0.8 + i * 2) * 0.6, 8 - R3[i] * 20 + cos(t * 0.4 + i) * 0.9, 0, 0, 0, 0.2 + 1.2 * pow(max(0, sin(t * 1.3 + i * 1.7)), 2)])
      yeux.forEach((g, i) => { const c = (((t + i * 1.7) % 4.2) + 4.2) % 4.2; g.scale.y = c < 0.16 ? 0.08 : 1; g.visible = m !== 8 })
    }
  },
})
