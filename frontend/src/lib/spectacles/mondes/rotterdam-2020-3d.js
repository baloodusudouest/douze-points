import { THREE, PI, TAU, sin, cos, abs, floor, max, min, pow, rvb, R1, R2, R3, R4 } from '../outils.js'
import { monde, S, V, X, AU, G, LI, CAM, poser } from './formes.js'
const tul = ['#ff3b30', '#ffc21f', '#ff6fb5', '#ffffff', '#8c3fe0', '#ff8a1f'].map(rvb)
// Les champs vus d'en haut, au petit matin : des rangs de couleur jusqu'à l'horizon, un canal, des moulins inventés.
export const MONDE = monde({
  nom: 'Les champs de tulipes',
  pal: ['#17305c', '#e88a5a', '#ffd08a', '#ff8fc0'], brume: '#b98a86', densite: 0.0085, env: 0.5, halo: 0.45, cle: '#ffe3c0', cleI: 2, cleP: [-14, 12, 8], contreI: 0.9, pI: 0.5,
  typo: { f: 'Lilita One', t: ['#ffffff', '#fff0c2', '#ffc24a'], an: 'chute', c3: '#ffe6d0' },
  or: ['#fff3b0', '#ff5a3c'],
  ciel: 'float h=p.y;vec3 s=mix(vec3(.95,.52,.30),vec3(.42,.34,.52),smoothstep(-.02,.22,h));s=mix(s,vec3(.07,.16,.40),smoothstep(.15,.75,h));float n=fbm(vec2(u.x*3.+t*.012,h*11.));s=mix(s,vec3(1.,.70,.56),smoothstep(.5,.8,n)*smoothstep(.55,.05,h)*.75);s+=vec3(1.,.66,.3)*exp(-length(vec2(u.x+.42,(h-.07)*1.5))*8.)*(.7+.5*e);return s*.5;',
  // une tulipe : six pétales fermés en coupe, vue d'en haut comme de côté
  geo: () => {
    const g = new THREE.LatheGeometry([[0, -0.5], [0.2, -0.46], [0.36, -0.28], [0.42, 0], [0.36, 0.26], [0.4, 0.5], [0.28, 0.34], [0.2, 0.05], [0, -0.1]].map((p) => new THREE.Vector2(...p)), 12), p = g.attributes.position
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = 1 + 0.16 * cos(3 * Math.atan2(z, x)) * max(0, y + 0.3); p.setXYZ(i, x * k, y + (y > 0.2 ? 0.14 * cos(3 * Math.atan2(z, x)) : 0), z * k) }
    g.computeVertexNormals()
    return g
  },
  mat: { rough: 0.55, lueur: 0.24, env: 0.8, double: true },
  sombre: 0.25,
  N: 4200, serre: 1.3, serreT: 1.3, taille: 1, voile: 0.42,
  cadre: { f: (a) => 0.94 + 0.13 * abs(sin(a * 3)), n: 200, c: '#ffc23c', rough: 0.5, e: 0.12, p: 0.18 },
  sol: { c: '#2c5a2a', y: -0.4, l: 260, p: 200 }, rig: [],
  vol: V.pousse(), retard: (i, a, b) => b[i] * 0.7 + a[i] * 0.3, eclat: X.saute(5),
  // vingt-huit rangs, une couleur par bande de deux
  repos: (i, t, o) => {
    const r = i % 28, j = floor(i / 28), c = r < 14 ? -1 : 1, x = c * (4 + (r % 14) * 1.5), z = 8 - j * 0.42, v = sin(t * 1.5 + x * 0.35 + z * 0.4)
    poser(o, x + (R1[i] - 0.5) * 0.5, 0.45 + (R2[i] - 0.5) * 0.2, z + (R3[i] - 0.5) * 0.3, 0.68 + R4[i] * 0.18, tul[floor((r % 14) / 2 + (c > 0 ? 3 : 0)) % 6], 0.9)
    o.rz = v * 0.12; o.ry = R1[i] * 6
  },
  draps: [[S.vague({ a: 0.7, f: 3, v: 2 }), 7.5, 4.9], [S.pente({ i: 0.55 }), 7.8, 5.4], [S.cylindre({ r: 10, creux: true }), 7.5, 4.9]],
  chiffre: S.vague({ a: 0.25, f: 2, v: 1.4 }), mises: ['bas', 'droite', 'gauche'], style: CAM.plongee(23),
  // un pays, un rang : il fleurit d'un pied par point
  place: (r, n) => [(r - (n - 1) / 2) * 1.02, 0.5, 5.5],
  tas: (j, o) => { o.z -= 0.5 + floor(j / 2) * 0.62; o.x += ((j % 2) - 0.5) * 0.46; o.y += 0.1 },
  unite: 0.62, etiq: [0, -0.2, 1], arrive: [0, -2, 0], ancres: { 8: [0, 0.2, 0] }, cam: { 8: [[0, 0.72, 27, 0.05, 0, 0], [0, 0.68, 28.5, 0.05, 0, 0]] }, petit8: 1, hTop: 34, pTop: 40, vide8: 1,
  chemin: (p) => [-5.5 + p * 12 + sin(p * 9) * 0.6, 2.6 + p * 7.6, 5 - p * 8],
  base: [0, 5.8, 0], groupe: G.vague(3.05, 6, 1.4, 1.35), autour: AU.fleur(0.56, 0.55, { k: 3, r: 4, l: 3.2 }), lien: LI.guirlande(0.5, 0.6),
  entree: (p) => ({ y: -(1 - p) * 9, s: 0.5 + 0.5 * p }),
  decor(K) {
    const terre = K.m('#4a3322', { rough: 1 }), vert = K.m('#2f7a33', { rough: 0.9, double: true }), bois = K.m('#5a2f1c', { rough: 0.8 }), toile = K.m('#f4ead8', { rough: 0.8, double: true })
    for (let r = 0; r < 28; r++) K.mets(K.cube(1.1, 0.14, 66), terre, (r < 14 ? -1 : 1) * (4 + (r % 14) * 1.5), -0.33, -24)
    // les feuilles des rangs
    K.semis(new THREE.ConeGeometry(0.1, 0.85, 4), vert, 2600, (i) => { const r = i % 28, c = r < 14 ? -1 : 1; return [c * (4 + (r % 14) * 1.5) + (R1[i] - 0.5) * 0.7, 0, 9 - R2[i] * 64, (R3[i] - 0.5) * 0.9, R4[i] * 6, (R4[i] - 0.5) * 0.9, 0.7 + R3[i] * 0.6] })
    // le canal au milieu, qui prend la couleur du ciel
    const eau = K.mets(K.plan(4.6, 130), K.m('#7c8fc0', { metal: 0.95, rough: 0.12 }), 0, -0.2, -52, [-PI / 2, 0, 0])
    for (const c of [-1, 1]) K.mets(K.cube(0.5, 0.35, 130), K.m('#3f6e32', { rough: 1 }), c * 2.5, -0.2, -52)
    const moulins = [[-15, -30, 1.25, 0.5], [17, -36, 1.35, -0.42], [-27, -52, 1.5, 0.36], [6.5, -62, 1.3, -0.5]].map(([x, z, s, v]) => {
      const g = K.grp(x, -0.4, z); g.scale.setScalar(s); g.rotation.y = -x * 0.02
      K.mets(K.cyl(1.5, 2.7, 7.4, 8), bois, 0, 3.7, 0, [0, PI / 8, 0], 1, g); K.mets(K.cyl(2.9, 2.9, 0.25, 8), toile, 0, 2.6, 0, [0, PI / 8, 0], 1, g); K.mets(K.boule(1.55, 20), K.m('#2c1a14', { rough: 0.7 }), 0, 7.5, 0, [0, 0, 0], [1, 0.85, 1.2], g)
      for (const y of [1.3, 4.6]) K.mets(K.plan(0.6, 0.9), K.lum('#ffd48a', 1.5), 0, y, 2.55 - y * 0.15, [-0.16, 0, 0], 1, g)
      const a = K.grp(0, 7.5, 2, g)
      for (let k = 0; k < 4; k++) { const b = K.grp(0, 0, 0, a); b.rotation.z = (k * PI) / 2; K.mets(K.cube(0.16, 6.4, 0.14), bois, 0, 3.2, 0, [0, 0, 0], 1, b); K.mets(K.plan(1.1, 5), toile, 0.62, 3.7, 0, [0, 0.12, 0], 1, b) }
      a.v = v
      return a
    })
    const ar = K.semis(new THREE.ConeGeometry(0.8, 5, 7), K.m('#33502c', { rough: 1 }), 60, (i) => [(R1[i] - 0.5) * 130, 2, -74 - R2[i] * 12, 0, 0, 0, 0.8 + R3[i] * 0.7])
    const pe = K.semis(K.plan(0.24, 0.16), K.m('#ffffff', { double: true, rough: 0.7 }), 150, () => [0, 0, 0]), C = ['#ff6a5a', '#ffd04a', '#ff9ccc', '#ffffff']
    const oi = K.semis(K.extr((s) => { s.moveTo(0, 0); s.quadraticCurveTo(0.5, 0.5, 1.1, 0.25); s.quadraticCurveTo(0.5, 0.25, 0, -0.14); s.quadraticCurveTo(-0.5, 0.25, -1.1, 0.25); s.quadraticCurveTo(-0.5, 0.5, 0, 0) }, 0.03, 0), K.m('#231a2c'), 9, () => [0, 0, 0])
    ar.visible = true; eau.renderOrder = -2
    return (t) => {
      moulins.forEach((a) => { a.rotation.z = t * a.v })
      pe.poser((i) => { const u = (((R1[i] + t * 0.025 * (0.6 + R2[i])) % 1) + 1) % 1; return [-24 + u * 48, 1.5 + R3[i] * 11 + sin(t * 1.2 + i) * 0.6, 7 - R4[i] * 18, t * 2 * R1[i], t * 1.7, i, 1, 1, 1, C[i % 4]] })
      oi.poser((i) => { const u = (((t * 0.02 + 0.3) % 1) + 1) % 1, k = i - 4; return [-44 + u * 88 - abs(k) * 1.5, 17 + sin(t * 0.5) + k * 0.35, -40 - abs(k), 0, 0, 0, 1, 0.5 + 0.9 * abs(sin(t * 4 + i)), 1] })
    }
  },
})
