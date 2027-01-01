import { THREE, PI, TAU, sin, cos, abs, floor, max, min, pow, mix, bruit, rvb, R1, R2, R3, R4 } from '../outils.js'
import { monde, S, V, X, AU, G, LI, CAM, poser } from './formes.js'
const bor = [rvb('#fff8e6'), rvb('#ffd21f'), rvb('#fff8e6')]
/** La route en lacets : u de 0 (en bas) à 1 (au col). */
const route = (u) => { const a = u * PI * 5, l = 15 - u * 8.5; return [sin(a) * l, 0.15 + u * 9.5, 5 - u * 24 + cos(a * 2) * 0.5] }
const relief = (x, z) => { const u = min(1, max(0, (5 - z) / 24)); return 0.1 + u * 9.5 - max(0, abs(x) - (17 - u * 9)) * 0.45 + bruit(x * 0.35, z * 0.4) * 0.35 * min(1, abs(x) * 0.2) }
const maillots = ['#e5322d', '#2f7fe0', '#ffd21f', '#1ea85a', '#ffffff', '#ff7ab0', '#ff8a1f', '#222a44']
// Une étape de montagne vue de l'hélicoptère : des lacets, un peloton, des prés. Aucune course ni équipe réelle : maillots et banderoles inventés.
export const MONDE = monde({
  nom: 'La grande course à vélo',
  pal: ['#1a4f9a', '#7fc0f0', '#ffd21f', '#ff6a4a'], brume: '#8fb8d8', densite: 0.0075, env: 0.55, halo: 0.35, cle: '#fff3d8', cleI: 2.1, cleP: [-12, 18, 10], contreI: 0.7, pI: 0.35, seuil: 1.2,
  typo: { f: 'Bowlby One', t: ['#ffffff', '#fff6c8', '#ffd21f'], an: 'masque', trait: '#14213f', te: 0.07, c3: '#fff0c0' },
  or: ['#ffffff', '#ffb01f'],
  ciel: 'float h=p.y;vec3 s=mix(vec3(.50,.72,.90),vec3(.06,.22,.56),smoothstep(0.,.7,h));float n=fbm(vec2(u.x*3.+t*.015,h*9.));s=mix(s,vec3(.95,.96,1.),smoothstep(.5,.78,n)*smoothstep(.7,.1,h)*.85);return s*.55;',
  // une borne kilométrique : un petit bloc au sommet arrondi
  geo: () => { const s = new THREE.Shape(); s.moveTo(-0.34, -0.46); s.lineTo(0.34, -0.46); s.lineTo(0.34, 0.12); s.absarc(0, 0.12, 0.34, 0, PI, false); s.closePath(); const g = new THREE.ExtrudeGeometry(s, { depth: 0.26, bevelEnabled: true, bevelSize: 0.04, bevelThickness: 0.04, bevelSegments: 1, curveSegments: 8 }); g.translate(0, 0, -0.13); return g },
  mat: { rough: 0.45, lueur: 0.16, env: 0.8, vernis: 0.5 },
  sombre: 0.38,
  N: 3400, serre: 1.2, serreT: 1.25, voile: 0.66, voile8: 0.62,
  cadre: { f: () => 1, n: 120, c: '#23262e', metal: 0.5, rough: 0.35, e: 0.13, p: 0.16 },
  sol: { c: '#4f8a3a', y: -0.9, l: 300, p: 220 }, rig: [],
  vol: V.roule(), retard: (i, a, b) => (b[i] * 0.4 + (i % 40) / 66), eclat: X.gerbe(8, 7),
  // les bornes bordent la route des deux côtés
  repos: (i, t, o) => {
    const u = (i + 0.5) / 3400, c = i % 2 ? 1 : -1, p = route(u), q = route(u + 0.002), dx = q[0] - p[0], dz = q[2] - p[2], l = Math.hypot(dx, dz) || 1
    poser(o, p[0] - (dz / l) * c * 0.95, p[1] + 0.3, p[2] + (dx / l) * c * 0.95, i % 12 < 2 ? 0.42 : 0.2, i % 12 < 2 ? bor[1] : bor[0], 0.9)
    o.ry = Math.atan2(dx, dz) + PI / 2
  },
  draps: [[S.vague({ a: 0.9, f: 3.4, v: 3.4 }), 7.5, 4.9], [S.pente({ i: 0.5 }), 7.7, 5.2], [S.vague({ a: 0.5, f: 2, v: 2.4 }), 7.5, 4.9]],
  chiffre: S.vague({ a: 0.25, f: 2.4, v: 2.4 }), mises: ['bas', 'gauche', 'droite'], style: CAM.plongee(23),
  // le jury : vingt-six coureurs, chacun sur sa ligne, une borne par point
  place: (r, n) => { const m = Math.ceil(n / 2), k = floor(r / m), q = r % m; return [k ? 0.6 : -11, 12.2 - q * (11.4 / m), 2] },
  tas: (j, o) => { o.x += 1.5 + floor(j / 2) * 0.34; o.y += ((j % 2) - 0.5) * 0.34 },
  unite: 0.34, etiq: [0, 0, 0.3], etiqC: 'droite', ancres: { 8: [0, 7.1, 0] }, cam: { 8: [[0, 0.16, 23, 0.06, 0, 0], [0, 0.16, 22, 0.06, 0, 0]] }, petit8: 1, hTop: 34, pTop: 38, vide8: 1, fond8: 1,
  chemin: (p) => { const q = route(0.1 + p * 0.86); return [q[0] * 0.55 + 1, q[1] + 1.9 + p, q[2] * 0.6 + 2.5] },
  base: [1, 6, 0], suivre: 0.7, groupe: G.triangle(3.3, 11, 1.25), autour: AU.soleil(0.5, 0.55, { k: 20, l: 5, r: 4.2, v: 0.6 }), lien: LI.tresse(0.5, 0.6),
  entree: (p) => ({ x: -(1 - p) * 16, rz: (1 - p) * TAU }),
  decor(K) {
    // la montagne, peinte en prés et en champs
    const g = K.plan(90, 52, 120, 70), po = g.attributes.position, co = new Float32Array(po.count * 3), P = ['#5f9e3c', '#7fb648', '#d8c25a', '#4b8636', '#a3c25a'].map(rvb), ro = rvb('#a99c8c'), ne = rvb('#f2f6ff')
    for (let i = 0; i < po.count; i++) { const x = po.getX(i), z = -14 - po.getY(i), y = relief(x, z), c = y > 9.8 ? ne : y > 8.2 ? ro : P[abs(floor(x / 5 + sin(z * 0.3)) * 3 + floor(z / 4) * 7) % 5], k = 0.75 + 0.25 * bruit(x, z); po.setXYZ(i, x, y, z); co[i * 3] = c[0] * k; co[i * 3 + 1] = c[1] * k; co[i * 3 + 2] = c[2] * k }
    g.setAttribute('color', new THREE.BufferAttribute(co, 3)); g.computeVertexNormals()
    const sol = K.m('#ffffff', { rough: 1, double: true }); sol.vertexColors = true; K.mets(g, sol)
    // la route : un ruban posé sur la pente
    const N = 420, v = [], f = []
    for (let i = 0; i <= N; i++) { const u = i / N, p = route(u), q = route(u + 0.002), dx = q[0] - p[0], dz = q[2] - p[2], l = Math.hypot(dx, dz) || 1; for (const c of [-1, 1]) v.push(p[0] - (dz / l) * c * 0.8, p[1] + 0.22, p[2] + (dx / l) * c * 0.8); if (i < N) f.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) }
    const rb = new THREE.BufferGeometry(); rb.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); rb.setIndex(f); rb.computeVertexNormals(); K.mets(rb, K.m('#4a4d57', { rough: 0.9, double: true }))
    // les sommets d'en face, les sapins, les spectateurs, les bottes de foin
    for (let i = 0; i < 9; i++) K.mets(new THREE.ConeGeometry(11 + R1[i] * 8, 17 + R2[i] * 12, 6), K.m(i % 2 ? '#5d7fa8' : '#7394b8', { rough: 1 }), (i - 4) * 15, 3, -58 - R3[i] * 16, [0, R4[i] * 6, 0])
    const surRoute = (u, d) => { const p = route(u), q = route(u + 0.003), dx = q[0] - p[0], dz = q[2] - p[2], l = Math.hypot(dx, dz) || 1; return [p[0] - (dz / l) * d, p[1], p[2] + (dx / l) * d, Math.atan2(dx, dz)] }
    K.semis(new THREE.ConeGeometry(0.55, 1.9, 7), K.m('#2c5c30', { rough: 1 }), 220, (i) => { const x = (R1[i] - 0.5) * 60, z = 2 - R2[i] * 34; return [x, relief(x, z) + (abs(x) < 17 - ((5 - z) / 24) * 9 ? -6 : 0.7), z, 0, 0, 0, 0.7 + R3[i] * 0.9] })
    K.semis(new THREE.CapsuleGeometry(0.11, 0.3, 3, 6), K.m('#ffffff', { rough: 0.8 }), 420, (i) => { const [x, y, z] = surRoute(0.03 + R1[i] * 0.94, (i % 2 ? 1 : -1) * (1.35 + R2[i] * 0.5)); return [x, y + 0.4, z, 0, 0, 0, 0.9 + R3[i] * 0.4, undefined, undefined, maillots[i % 8]] })
    // le peloton : un cadre, deux roues, un dos penché
    const nb = 46, rou = K.semis(K.tore(0.2, 0.035, 20), K.m('#15171d', { metal: 0.5, rough: 0.4 }), nb * 2, () => [0, 0, 0]), dos = K.semis(new THREE.CapsuleGeometry(0.13, 0.36, 4, 8), K.m('#ffffff', { rough: 0.6 }), nb, () => [0, 0, 0, 0, 0, 0, 1, 1, 1, '#ffffff']), te = K.semis(K.boule(0.13, 10), K.m('#ffffff', { rough: 0.3 }), nb, () => [0, 0, 0, 0, 0, 0, 1, 1, 1, '#ffffff'])
    // l'arche du col et ses fanions
    const c = route(0.97)
    for (const s of [-1, 1]) K.mets(K.cyl(0.14, 0.14, 3.2, 12), K.m('#ffd21f', { rough: 0.5 }), c[0] + s * 1.7, c[1] + 1.6, c[2])
    K.mets(K.cube(3.9, 0.8, 0.4), K.m('#ffd21f', { rough: 0.5, em: '#a87a00', emI: 0.4 }), c[0], c[1] + 3.2, c[2])
    const fa = K.semis(K.plan(0.34, 0.24), K.m('#ffffff', { double: true }), 120, () => [0, 0, 0, 0, 0, 0, 1, 1, 1, '#fff']), mg = K.semis(K.boule(0.9, 14), K.m('#ffffff', { rough: 1, alpha: 0.5 }), 26, (i) => [(i % 2 ? 1 : -1) * (16 + R1[i] * 26), 9 + R2[i] * 8, -18 - R3[i] * 20, 0, 0, 0, 1.4 + R4[i] * 2, 0.8, 1])
    return (t, m, E) => {
      const v0 = ((((t * 0.012 + 0.2) % 0.84) + 0.84) % 0.84) + 0.06, L = []
      for (let i = 0; i < nb; i++) L.push(surRoute(v0 + (i < 5 ? 0.05 + i * 0.004 : 0) - (i >= 5 ? floor((i - 5) / 3) * 0.0042 : 0), i < 5 ? 0 : ((i % 3) - 1) * 0.42 + sin(t * 1.3 + i) * 0.08))
      rou.poser((k) => { const [x, y, z, a] = L[k >> 1], d = k % 2 ? 0.27 : -0.27; return [x + sin(a) * d, y + 0.44, z + cos(a) * d, 0, a + PI / 2, 0] })
      dos.poser((i) => { const [x, y, z, a] = L[i]; return [x, y + 0.86 + 0.03 * sin(t * 9 + i), z, 0.95 * cos(a), a, 0.3 * sin(t * 9 + i) * 0.2 - 0.95 * 0, 1, 1, 1, maillots[i % 8]] })
      te.poser((i) => { const [x, y, z, a] = L[i]; return [x + sin(a) * 0.26, y + 1.1, z + cos(a) * 0.26, 0, 0, 0, 1, 1, 1, maillots[(i * 3 + 2) % 8]] })
      fa.poser((i) => { const s = i % 2 ? 1 : -1, k = floor(i / 2) / 59; return [c[0] + s * (1.7 + k * 9), c[1] + 3.3 - sin(k * PI * 3) ** 2 * 0.5 - k * 1.2, c[2] + k * 2, 0, sin(t * 4 + i) * 0.5, 0, 1, 1, 1, maillots[i % 7]] })
      mg.position.x = sin(t * 0.03) * 3
      fa.visible = m !== 8
    }
  },
})
