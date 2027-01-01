// 1.78 : le moteur commun des villes en photo. Toutes ont reçu le même jeu de douze photos (un axe, une ouverture, un profil, des sièges,
// un mur nu, la nuit puis l'aube…) : ce fichier sait les mettre en scène ; la fiche de chaque ville (villes/<nom>.js) dit ce qui est à elle :
// l'objet qui vaut un point, ce qui porte un drapeau, comment les choses arrivent, où l'on regarde, la police, les couleurs, les mots.
// Tout est placé en coordonnées de photo (u, v de 0 à 1) à une distance Z ; la caméra reste là où la photo a été prise. Rien ne dépend d'autre
// chose que du temps donné : le même dessin sert en direct et dans le film.
import { Spectacle as Nyhavn } from './copenhague2014.js'; import * as P from './pieces.js'; import { carte, sol, cadre, lier, F } from './fonds.js'
import { points } from './lampions.js'; import { Oiseaux } from './toits.js'; import SEUILS from './seuils.json'
import { TAU, PI, sin, cos, abs, min, max, floor, pow, sqrt, cl, mix, pas, sortie, rebond, R1, R2, R3, R4 } from './outils.js'
const { THREE, V3, C, temps } = P, W = 1920, H = 1080, MES = 1.697, F2 = '"Barlow Condensed"'
const interp = (t, K) => { let i = 0; while (i < K.length - 2 && t > K[i + 1][0]) i++; const A = K[i], B = K[i + 1], p = pas(t, A[0], B[0]); return A.slice(1).map((v, j) => mix(v, B[j + 1], p)) }
const so = (t, a, b) => sortie((t - a) / (b - a)), pl = (n, un, des) => (n > 1 ? des : un)

/** Les objets d'une ville, par centaines : un objet montré = un point, jamais plus. */
export class Semis {
  constructor(S, n, V, ob = V.V.objet) {
    const m = ob.mat ?? {}, mat = new THREE.MeshPhysicalMaterial({ color: '#fff', metalness: m.metal ?? 0.1, roughness: m.rough ?? 0.5, envMapIntensity: m.env ?? 1, clearcoat: m.vernis ?? 0, side: m.double ? 2 : 0, flatShading: !!m.facettes, map: m.map ? m.map(V) : null, transparent: !!m.alpha, alphaTest: m.alpha ? 0.35 : 0 })
    const l = { value: m.lueur ?? 0.15 }
    mat.onBeforeCompile = (s) => { s.uniforms.uL = l; s.fragmentShader = 'uniform float uL;\n' + s.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=diffuseColor.rgb*uL;') }
    this.n = max(1, n); this.i = 0; this.O = new THREE.Object3D(); this.c = new THREE.Color()
    this.m = new THREE.InstancedMesh(ob.geo(V), mat, this.n); this.m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(this.n * 3).fill(1), 3); this.m.frustumCulled = false; this.m.count = 0; S.add(this.m)
    this.pal = ob.pal ?? ['#ffffff']; this.penche = ob.penche ?? [0, 0, 0]
  }
  debut() { this.i = 0 }
  pose(x, y, z, s, c = null, k = 1, r = null) {
    if (this.i >= this.n || s <= 0.0001) return
    const O = this.O, p = this.penche, i = this.i++
    O.position.set(x, y, z); O.rotation.set(p[0] + (r?.[0] ?? 0), p[1] + (r?.[1] ?? 0), p[2] + (r?.[2] ?? 0)); O.scale.setScalar(s); O.updateMatrix(); this.m.setMatrixAt(i, O.matrix)
    if (Array.isArray(c)) this.c.setRGB(c[0], c[1], c[2], THREE.SRGBColorSpace); else this.c.set(c ?? this.pal[i % this.pal.length])
    this.m.setColorAt(i, this.c.multiplyScalar(k))
  }
  fin() { this.m.count = this.i; this.m.instanceMatrix.needsUpdate = this.m.instanceColor.needsUpdate = true }
}

/** Comment une chose arrive : `e` de 0 (pas là) à 1 (posée). Rend l'écart [dx, dy, dz, taille, rotation]. */
const VOLS = {
  pluie: (e, i) => { const r = 1 - e; return [0, pow(r, 1.5) * 15, 0, e > 0 ? 1 : 0, [r * 3 * R1[i], r * 4 * R2[i], r * 3]] },
  jet: (e, i) => { const r = 1 - e; return [(R1[i] - 0.5) * 16 * r, -r * 11 + sin(e * PI) * 3.4, r * 4, cl(e * 6), [r * 7 * R2[i], r * 6, r * 5 * R3[i]]] },
  eclot: (e, i) => [0, 0, 0, max(0, rebond(e)), [0, 0, (1 - e) * (R1[i] - 0.5) * 2.4]],
  vent: (e, i) => { const r = pow(1 - e, 1.5); return [-r * 26, sin(r * 7 + i) * r * 4, r * 5 * (R2[i] - 0.3), cl(e * 5), [r * 9 * R1[i], r * 11, r * 8 * R3[i]]] },
  spirale: (e, i) => { const r = pow(1 - e, 1.6), a = r * 5 + R1[i] * TAU; return [cos(a) * r * 15, sin(a) * r * 9, r * 3, cl(e * 5), [0, r * 9, r * 6]] },
  face: (e, i) => { const r = pow(1 - e, 2); return [(R1[i] - 0.5) * r * 5, (R2[i] - 0.5) * r * 4, r * 9, cl(e * 7), [r * 3 * R3[i], r * 3, r * 2]] },
  monte: (e, i) => { const r = 1 - e; return [sin(r * 6 + i) * r * 1.6, -pow(r, 1.3) * 14, 0, cl(e * 6), [0, r * 4 * (R1[i] - 0.5), sin(r * 9 + i) * 0.5 * r]] },
}

/** Ce qui flotte dans l'air du lieu, d'un moment à l'autre. */
class Air {
  constructor(S, ph, genre, { c = ['#ffffff'], n = 130, k = 1 } = {}) {
    Object.assign(this, { ph, genre, n }); const long = genre === 'pluie'
    this.m = new THREE.InstancedMesh(new THREE.PlaneGeometry(long ? 0.018 : 1, long ? 0.9 : 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: 2, blending: long || genre === 'braises' || genre === 'poussiere' ? THREE.AdditiveBlending : THREE.NormalBlending,
      vertexShader: 'varying vec2 u;varying vec3 c;void main(){u=uv*2.-1.;c=instanceColor;gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}',
      fragmentShader: `varying vec2 u;varying vec3 c;void main(){${long ? 'float a=(1.-abs(u.y))*.34;' : genre === 'petales' ? 'vec2 q=u;q.x*=1.+.5*q.y;float a=smoothstep(1.,.86,length(q))*.92;' : 'float a=pow(max(0.,1.-length(u)),1.3);'}gl_FragColor=vec4(c,a);}` }), n)
    this.m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(n * 3).fill(1), 3); this.m.frustumCulled = false; this.m.renderOrder = 20
    for (let i = 0; i < n; i++) this.m.setColorAt(i, C(c[i % c.length], k)); this.O = new THREE.Object3D(); S.add(lier(this.m))
  }
  maj(t) {
    const g = this.genre, v = { pluie: 1.5, neige: 0.055, braises: -0.11, petales: 0.085, poussiere: -0.012 }[g], tl = { pluie: 1, neige: 0.0075, braises: 0.0065, petales: 0.013, poussiere: 0.005 }[g], O = this.O
    for (let i = 0; i < this.n; i++) {
      const Z = 5 + R1[i] * 20, h = (((R2[i] + t * v * (0.7 + R3[i] * 0.6)) % 1) + 1) % 1, b = g === 'pluie' ? h * 0.05 : 0.018 * sin(t * (0.7 + R4[i]) + i * 1.7), p = this.ph.point(-0.05 + R3[(i * 7) % 4000] * 1.1 + b, -0.05 + h * 1.1, Z)
      O.position.copy(p); O.scale.setScalar(g === 'pluie' ? Z * 0.055 : tl * Z * (0.6 + R4[i])); O.rotation.set(0, 0, 0)
      if (g === 'petales') O.rotation.set(t * 1.3 * R1[i] + i, t * 1.7 * R2[i], t + i); else if (g === 'pluie') O.rotation.z = -0.05
      O.updateMatrix(); this.m.setMatrixAt(i, O.matrix)
    }
    this.m.instanceMatrix.needsUpdate = true
  }
}

export class Ville extends Nyhavn {
  constructor(g, d, A, o) { super(g, d, A, o); const V = this.V; Object.assign(this.tx.typo, { f: V.police, t: V.titres ?? ['#fffdf6', '#ffe2ac'], dy: V.dy ?? 0 }) }
  get N() { return (this.n_ ||= Object.fromEntries(Object.keys(this.A.photos).map((k) => [k.slice(0, 2), k]))) }
  tex(n) { return (this.tx_ ||= {})[n] ||= (() => { const t = new THREE.Texture(this.A.photos[n]); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.wrapS = t.wrapT = THREE.MirroredRepeatWrapping; t.needsUpdate = true; return t })() }
  toile(code) { return (this.vo ||= {})[code] ||= P.toileTex(800, 600, (x, l, h) => { x.imageSmoothingQuality = 'high'; x.drawImage(this.A.drapeaux[code], 6, 0, 788, 600, 0, 0, l, h) }) }
  get mat12() { return this.tex(this.N[this.V.grain ?? 12]) }
  /** Le drapeau d'un pays pris dans la matière de la ville (sable, glace, marbre, tôle…). */
  matiere(code, a = 0.85) { return (this.vo ||= {})['m' + code] ||= P.toileTex(800, 600, (x, l, h) => { x.imageSmoothingQuality = 'high'; x.drawImage(this.A.drapeaux[code], 6, 0, 788, 600, 0, 0, l, h); const im = this.gris; x.globalCompositeOperation = 'multiply'; x.globalAlpha = a; x.drawImage(im, 0, 0, l, h); x.globalCompositeOperation = 'soft-light'; x.globalAlpha = 0.5; x.drawImage(im, 0, 0, l, h); x.globalCompositeOperation = 'source-over'; x.globalAlpha = 1 }) }
  /** La matière sans sa couleur : elle donne du grain à un drapeau sans changer ses teintes. */
  get gris() { return this.gr12 ||= (() => { const c = document.createElement('canvas'); c.width = 800; c.height = 600; const x = c.getContext('2d'); x.drawImage(this.A.photos[this.N[this.V.grain ?? 12]], 0, 0, 800, 600); const d = x.getImageData(0, 0, 800, 600), p = d.data; let s = 0; for (let i = 0; i < p.length; i += 4) s += p[i] * 0.3 + p[i + 1] * 0.6 + p[i + 2] * 0.1; const m = s / (p.length / 4); for (let i = 0; i < p.length; i += 4) { const l = Math.min(255, 205 + (p[i] * 0.3 + p[i + 1] * 0.6 + p[i + 2] * 0.1 - m) * 1.15); p[i] = p[i + 1] = p[i + 2] = l } x.putImageData(d, 0, 0); return c })() }
  /** Les couleurs d'un drapeau, sur une grille. */
  grille(code, nx, ny) {
    const cle = `${code}|${nx}|${ny}`, m = (this.gr_ ||= new Map()); if (m.has(cle)) return m.get(cle)
    const c = document.createElement('canvas'); c.width = nx; c.height = ny; const x = c.getContext('2d', { willReadFrequently: true }); x.imageSmoothingQuality = 'high'; x.drawImage(this.A.drapeaux[code], 0, 0, nx, ny); const d = x.getImageData(0, 0, nx, ny).data, L = []
    for (let i = 0; i < nx * ny; i++) L.push([d[i * 4] / 255, d[i * 4 + 1] / 255, d[i * 4 + 2] / 255]); m.set(cle, L); return L
  }
  oublier() { this.gr_ = null }
  /** Le drapeau d'un pays sur ce qui le porte ici ; `l` : sa largeur. */
  porte(code, l, k = 0) { const q = this.V.porteur(this, code, l, k); q.anime ||= () => {}; return q }
  /** Une photo et sa lumière. `n` : son numéro. */
  lieu(n, o = {}) {
    const V = this.V, q = { vh: 0.5, k: 1, ...V.photos?.[n], ...o }, nom = this.N[n], ph = this.photo(nom, { vh: q.vh, vx: q.vx ?? 0.5, pos: V3(0, 0, 0), k: q.k, tex2: o.avec ? this.tex(this.N[o.avec]) : undefined }), L = V.lumiere ?? {}
    const S = this.lum(this.env(nom, q.vh, L.env ?? 1.2), { h: q.h ?? L.h ?? 0.75, e: L.e ?? 0.8, h0: L.h0 ?? '#cfdcff', h1: L.h1 ?? '#4a3a2c', dir: L.dir ?? [['#fff0dc', 1.7, -5, 8, 10], ['#9fb8ff', 0.5, 9, 3, 6]] })
    S.add(carte(ph, 90, { zone: q.zone ?? [-0.3, 1.3, -0.3, 1.3] }))
    const libre = o.libre && q.sol && q.vh + (q.sol.h * 1.5 * F) / 22 < o.libre
    if (q.sol && !libre) S.add(sol(ph, -q.sol.h, -90, 90, -89, -0.4, { eau: q.sol.eau ?? 0, kr: q.sol.kr ?? 0.7, am: q.sol.am ?? 0.14 }))
    const air = o.air !== 'sans' && (o.air ?? q.air ?? V.air?.genre) ? new Air(S, ph, o.air ?? q.air ?? V.air.genre, V.air) : null, oi = V.oiseaux && o.oiseaux !== false && q.oiseaux !== false ? new Oiseaux(S, 14, 0.5, V.oiseaux) : null, fa = []
    for (const [i, c] of (o.faisceaux ? V.faisceaux ?? [] : []).entries()) { const m = P.cone(26, 3.4, c, V.faisceauK ?? 0.17), n_ = V.faisceaux.length, p = ph.point((i + 0.5) / n_, -0.12, 19); m.position.copy(p); m.a = i; S.add(lier(m)); fa.push(m) }
    return { ph, S, sol: q.sol, pied: (u, Z) => { const p = ph.point(u, 0, Z); p.y = -(q.sol?.h ?? 2); return p }, vit: (t) => {
      air?.maj(t); fa.forEach((m, i) => { m.rotation.z = -PI / 2 + sin(t * 0.7 + i * 1.9) * 0.34; m.rotation.y = sin(t * 0.43 + i) * 0.3 })
      oi?.maj((i) => { const u = (((R1[i * 3] + t * (0.018 + R2[i] * 0.02)) % 1) + 1) % 1, p = ph.point(-0.1 + u * 1.2, 0.07 + R3[i] * 0.22 + 0.012 * sin(t + i), 26 + R4[i] * 14); return [p.x, p.y, p.z, 0] })
    } }
  }
  vol(e, i, genre = this.V.vol) { return e <= 0 ? [0, 0, 0, 0, null] : e >= 1 ? [0, 0, 0, 1, null] : VOLS[genre](e, i) }
  /** Pose un objet en chemin vers (x, y, z). */
  jeter1(L, e, i, x, y, z, s, c, k = 1, r = null, genre) { const [a, b, d, m, q] = this.vol(e, i, genre); if (m > 0) L.pose(x + a, y + b, z + d, s * m, c, k, q && r ? [q[0] + r[0], q[1] + r[1], q[2] + r[2]] : q ?? r) }
  /** Un mot ou un chiffre en objets : [[x, y], …] centrés, une unité entre deux points du dessin ; `n` : objets par côté de point. */
  lettre(mot, n = 2) { const L = [], m = Math.round(n / this.hob); for (const [x, y, k] of points(mot)) for (let a = 0; a < n; a++) for (let b = 0; b < m; b++) L.push([x + (a + 0.5) / n - 0.5, y - 3 + (b + 0.5) / m - 0.5, k]); return L }
  /** La hauteur d'un objet pour une largeur de 1 : un conteneur ou une sardine s'empile plus serré qu'un cube. */
  get hob() { return this.V.objet.h ?? 1 }
  derive(t, a = 0.12) { return [sin(t * 0.41) * a, cos(t * 0.33) * a * 0.5, 0] }
  get mots() { return this.V.mots }
  get teintes_() { return { enc: '#101a30', bord: '#ffffff', creme: '#fff4de', or: '#ffcf6b', ...this.V.c } }
  /** Le panneau de la ville, pour tout ce qui se lit dans un cadre. */
  panneau(x, X, Y, l, h, r = 14) {
    const c = this.teintes_; x.save(); x.shadowColor = 'rgba(0,0,0,.6)'; x.shadowBlur = 46; x.fillStyle = c.bord; x.beginPath(); x.roundRect(X, Y, l, h, r); x.fill(); x.shadowBlur = 0
    x.beginPath(); x.roundRect(X + 9, Y + 9, l - 18, h - 18, max(2, r - 6)); x.clip(); x.fillStyle = c.enc; x.fillRect(X, Y, l, h); x.globalAlpha = 0.3; x.globalCompositeOperation = 'soft-light'; x.drawImage(this.A.photos[this.N[this.V.grain ?? 12]], X, Y, l, max(h, l * 0.66)); x.restore()
  }
  ecrit(s, X, Y, px, c, m, f = `"${this.V.police}", ${F2}`, g = 700) { const x = this.x; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = c; x.font = `${g} ${px}px ${f}`; const w = x.measureText(s).width; if (w > m) x.font = `${g} ${(px * m) / w}px ${f}`; x.fillText(s, X, Y + (this.V.dy ?? 0) * px * (f === F2 ? 0 : 1)) }

  // ═════ 1. Un invité arrive, dans l'ouverture de la ville
  s0() {
    const V = this.V, q = V.photos?.['02'] ?? {}, R = SEUILS[V.nom][this.N['02']], Z = 20, ph = this.photo(this.N['02'], { vh: 0.5, pos: V3(0, 0, 0), k: 1 }), S = this.lum(this.env(this.N['01'], 0.5), { h: 0.8, h0: '#ffe9c8', h1: '#4a3a2c', dir: [['#fff0dc', 1.5, 4, 5, 9]] }), lg = Z / F, ht = lg / 1.5, oW = (R[2] - R[0]) * lg, oH = (R[3] - R[1]) * ht, ce = ph.point((R[0] + R[2]) / 2, (R[1] + R[3]) / 2, Z)
    const fo = new THREE.Mesh(new THREE.PlaneGeometry(lg, ht), new THREE.MeshBasicMaterial({ map: this.tex(this.N['02']), transparent: true })); fo.position.set(0, 0, -Z); fo.renderOrder = 6; S.add(fo)
    for (const k of [-1, 1]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(lg, ht), new THREE.MeshBasicMaterial({ map: this.tex(this.N['02']), side: 2 })); m.scale.x = -1; m.position.set(k * lg, 0, -Z - 0.01); S.add(m) }
    const de = this.tex(this.N[q.derriere ?? '04']), dh = max(oH * 1.25, oW * 1.25 / 1.5), fd = new THREE.Mesh(new THREE.PlaneGeometry(dh * 1.5, dh), new THREE.MeshBasicMaterial({ map: de })); fd.position.set(ce.x, ce.y, -Z - 1.1); S.add(fd)
    const z1 = q.z ?? cl(min(0.40 / (R[2] - R[0]), 0.84375 / (R[3] - R[1] + 0.07)), 1.12, 2.5), cx0 = (R[0] + R[2]) / 2, mx = (1 - 1 / z1) / 2, cx1 = cl(cx0 - 0.20 / z1, 0.5 - mx, 0.5 + mx), my = (1 - 0.84375 / z1) / 2, cy1 = cl((R[1] + R[3]) / 2, 0.5 - my, 0.5 + my)
    // une ouverture large : les invités à droite, la place du texte à gauche
    const large = oW / lg > 0.34, gens = this.D.gens, n = max(1, min(3, gens.length)), dr = min(R[2], cx1 + 0.48 / z1), ga = large ? max(R[0], cx1 - 0.04 / z1) : R[0], lu_ = (dr - ga) * lg, pile = n > 1 && oH / oW > 1.9, hP = pile ? min((oW * 0.96) / 0.8, (oH * 0.94) / n) : min(oH * (q.haut ?? 0.84), (lu_ * 0.96) / (n * 0.82)), l = hP / 0.5527, pasX = hP * 0.82, xc = ((dr + ga) / 2 - 0.5) * lg, qui = Array.from({ length: n }, (_, k) => { const p = this.passager(k, l); p.renderOrder = 4; S.add(p); p.x0 = pile ? ce.x : xc + (k - (n - 1) / 2) * pasX; p.y0 = pile ? (n - 1 - k) * hP : 0; return p })
    const pan = [-1, 1].map((s) => { const g = new THREE.PlaneGeometry(oW * 0.52, oH * 1.06), u = g.attributes.uv; for (let i = 0; i < 4; i++) u.setXY(i, u.getX(i) * 0.5, u.getY(i) * ((oH / oW) * 0.9)); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: this.mat12 })); m.position.set(ce.x + s * oW * 0.255, ce.y, -Z - 0.35); m.renderOrder = 5; S.add(m); m.s = s; return m })
    const L = new Semis(S, 46, this), lu = P.eclat(this.teintes_.or, 0.28, max(oW, oH) * 1.5); lu.position.set(ce.x, ce.y, -Z + 0.6); lu.renderOrder = 9; S.add(lu)
    const tw = (k) => L.pal[k % L.pal.length]
    return { S, bl: 0.28, maj: (t, c) => {
      const o = pas(t, 2.5, 3.5), a = pas(t, 2.2, 3.2), g = V.seuil ?? 'cotes'
      pan.forEach((m) => { if (g === 'cotes') m.position.x = ce.x + m.s * oW * mix(0.255, 0.8, o); else m.position.y = ce.y + (g === 'haut' ? 1 : -1) * oH * 1.1 * o; m.visible = o < 0.995; m.material.color.setScalar(mix(0.55, 0.8, a)) })
      fd.material.color.setScalar(mix(0.05, q.fond ?? 0.62, a)); qui.forEach((p, k) => { const e = pas(t, 2.9 + k * 0.22, 3.7 + k * 0.22); p.material.uniforms.c.value.set('#fff0dc').multiplyScalar(mix(0.05, 0.98, a)); p.position.set(p.x0 + sin(t * 1.1 + k) * 0.01, ce.y - oH / 2 + hP * 0.5 + p.y0 - (1 - e) * hP * 0.35 + oH * (pile ? 0 : q.leve ?? 0), -Z - 0.5 - k * 0.02) })
      fo.material.color.setScalar(mix(0.8, 1.02, a)); lu.material.opacity = 0.35 * a + 0.9 * Math.exp(-max(0, t - 3.4) * 3) * (t > 3.4 ? 1 : 0)
      const [z, cx, cy] = interp(t, [[0, 1.12, 0.5, 0.5], [2.4, mix(1.12, z1, 0.4), mix(0.5, cx1, 0.5), mix(0.5, cy1, 0.5)], [4.8, z1, cx1, cy1], [10, z1 * 1.02, cx1, cy1], [11.8, 1.14, 0.5, 0.5], [13, 1.12, 0.5, 0.5]])
      L.debut(); for (let i = 0; i < 46; i++) { const e = cl((t - 3.3 - R1[i] * 1.6) / 1.1), v = (i * 0.618) % 1, s = (i % 2 ? 1 : -1), x = ce.x + s * (oW * 0.5 + 0.5 + R2[i] * 2.4), y = ce.y - oH / 2 + v * oH * 1.05; this.jeter1(L, e, i, x + sin(t * 0.8 + i) * 0.06, y + cos(t * 0.9 + i) * 0.06, -Z + 0.9 + R3[i], 0.16 + 0.16 * R4[i], tw(i), 1, [t * 0.3 * (R1[i] - 0.5), t * 0.5 * (R2[i] - 0.5), 0]) } L.fin()
      cadre(c, ph, { d: [0, 0, 0], z: z * (1 + 0.004 * sin(t)), cx, cy })
    } }
  }
  t0(t) {
    const c = this.teintes_, q = pas(t, 10, 10.5), x = this.x, o = this.V.photos?.['02']?.texte ?? 300, g = this.D.gens[0]
    this.tx.T(this.mots.bienvenue, 92, o, 84, { al: 'g', p: (t - 4) / 0.6, q, max: 800 }); this.tx.T(this.noms() + ' !', 88, o + 132, 150, { al: 'g', p: (t - 4.5) / 0.6, q, max: 760, c: c.creme }); this.tx.T(this.roles(), 94, o + 250, 54, { al: 'g', f: 2, p: (t - 5.4) / 0.6, q, c: g?.jury ? c.or : '#fff' })
    if (t < 10.4 && t > 0.7) { x.globalAlpha = 1 - q; this.tx.qr(236, 770, 230); x.globalAlpha = 1 }
  }

  // ═════ 2. Ce soir : le mot de la soirée, taillé dans la matière du lieu
  s1() {
    const V = this.V, o = { u: 0.5, v: 0.56, Z: 24, l: 1, ...V.soir }, { ph, S, vit } = this.lieu(o.photo ?? '01', { faisceaux: true }), mt = V.lettres ?? {}, face = new THREE.MeshPhysicalMaterial({ map: mt.nu ? null : this.mat12, color: mt.c ?? '#ffffff', emissive: mt.e ?? '#ffffff', emissiveMap: mt.nu ? null : this.mat12, emissiveIntensity: mt.k ?? 0.35, metalness: mt.metal ?? 0.05, roughness: mt.rough ?? 0.5, clearcoat: mt.vernis ?? 0.2 }), fl = new THREE.MeshStandardMaterial({ color: mt.flanc ?? '#6a4a2c', metalness: mt.metal ?? 0.2, roughness: 0.5 })
    const L = P.lettres(this.D.mot || 'CE SOIR', { face, flanc: fl, p: 0.17, b: 0.02, esp: 0.06 }), x0 = L.length ? min(...L.map((m) => m.position.x)) - 0.35 : -1, x1 = L.length ? max(...L.map((m) => m.position.x)) + 0.35 : 1, K = min(0.19 * o.Z, (0.70 * o.Z) / (x1 - x0)) * o.l, G = new THREE.Group(), b = ph.point(o.u, o.v, o.Z), n = 64, J = new Semis(S, n, this)
    G.add(...L); G.scale.setScalar(K); G.position.set(b.x - ((x0 + x1) / 2) * K, b.y, b.z); S.add(G); L.forEach((m) => { m.x0 = m.position.x }); const lo = (x1 - x0) * K, s = o.Z * 0.021 * (V.objet.soir ?? 1)
    return { S, bl: 0.3, maj: (t, c) => {
      vit(t); ph.u.k.value = (V.photos?.[o.photo ?? '01']?.k ?? 1) * mix(1, o.sombre ?? 0.72, pas(t, 0.6, 4)); face.emissiveIntensity = (mt.k ?? 0.35) * (1 + 1.6 * Math.exp(-max(0, t - 5.2) * 2.4) * (t > 5.2 ? 1 : 0))
      L.forEach((m, i) => { const [a, e_, d, z, r] = this.vol(cl((t - 3.1 - i * 0.13) / 0.95), i * 5 + 2, V.volLettres ?? V.vol); m.visible = z > 0; m.position.set(m.x0 + a / K, e_ / K, d / K); m.scale.setScalar(max(0.001, z)); m.rotation.set(r?.[0] ?? 0, r?.[1] ?? 0, r?.[2] ?? 0) })
      J.debut(); for (let i = 0; i < n; i++) { const e = cl((t - 4.1 - R1[i] * 0.9) / 1), v = (i + 0.5) / n, h = i % 2; this.jeter1(J, e, i, b.x + (v - 0.5) * lo * 1.08, b.y + (h ? 0.82 * K : -0.13 * K) + sin(t * 1.3 + v * 14) * 0.08, b.z + 0.5, s, null, 1, [0, t * 0.5 + i, 0]) } J.fin()
      const [d, z, cy] = interp(t, [[0, 0.5, 1.28, o.cy0 ?? 0.5], [3.6, 0.15, 1.14, o.cy ?? 0.5], [10, -0.3, 1.1, o.cy ?? 0.5]]); cadre(c, ph, { d: [sin(t * 0.3) * 0.2, 0.05, d], z, cy })
    } }
  }
  t1(t) { this.tx.T('Ce soir', 960, 300, 200, { p: (t - 0.8) / 0.6, q: pas(t, 2.7, 3.2) }); const [a, b] = this.D.titre.length > 1 ? this.D.titre : ['', this.D.titre[0]]; this.tx.T(a, 960, 876, 58, { p: (t - 4) / 0.5, f: 2, max: 1700 }); this.tx.T(b, 960, 972, 104, { p: (t - 4.2) / 0.5, max: 1700, c: this.teintes_.creme }) }

  // ═════ 3. Le défilé : un pays par voiture, comme on se déplace ici
  s2() {
    const V = this.V, o = { mode: 'travers', photo: '03', Z: 13, v: 0.46, vx: 0.45, l: 1, ...V.defile }, D = this.D, six = (this.six = D.defile || []), tours = o.mode === 'rangee' ? 2 + Math.ceil((six.length * 12.4) / 92) : o.vx ? 1 + Math.ceil((six.length * MES * o.vx + 14) / 92) : 1, { ph, S, vit } = this.lieu(o.photo, { zone: o.mode === 'loin' || !o.vx ? undefined : [-1, tours + 1, -0.3, 1.3] })
    const B = six.map((ids, k) => { const n = ids.length, g = new THREE.Group(), l = (n > 1 ? min(3.5, 9.6 / n) : 4.7) * (o.Z / 13) * o.l; g.nb = n; g.q = ids.map((i, j) => { const q = this.porte(D.pays[i].code, l, k * 3 + j); q.position.x = (j - (n - 1) / 2) * (l * 1.16); g.add(q); return q }); S.add(g); return g }), n = 54, J = new Semis(S, n, this), y = ph.point(0.5, o.v, o.Z).y, ax = o.axe ?? [0.5, 0.5]
    return { S, bl: 0.28, maj: (t, c) => {
      vit(t); let cx = 0
      if (o.mode === 'rangee') { const k = min(max(0, six.length - 1), floor(t / MES)), u = t / MES - k; cx = (k + (k ? pas(u, 0, 0.36) - 1 : 0)) * 12.4 * (o.Z / 13) + (u - 0.5) * 0.5; B.forEach((g, i) => { const v = t / MES - i, e = cl((v + 0.28) / 0.5); g.visible = v > -0.3 && v < 2; const [a, b, d, m, r] = this.vol(i ? e : max(e, 0.55), i * 7 + 3, o.vol ?? 'pluie'); g.position.set(i * 12.4 * (o.Z / 13) + a * 0.4, y + b * 0.55, -o.Z + min(d, o.Z * 0.5)); g.scale.setScalar(max(0.001, m)); g.rotation.z = (r?.[2] ?? 0) * 0.12 }) }
      else if (o.mode === 'loin') B.forEach((g, k) => { const u = t / MES - k; g.visible = u > -1.6 && u < 1.12; if (!g.visible) return; const Z = u < 0 ? mix(70, o.Z * 1.5, pow(cl((u + 1.6) / 1.6), 0.55)) : u < 0.78 ? mix(o.Z * 1.5, o.Z * 1.12, u / 0.78) : mix(o.Z * 1.12, 2.2, pow((u - 0.78) / 0.34, 1.7)), e = pow(cl((u - 0.74) / 0.38), 1.5), a = ph.point(ax[0], ax[1], Z), b = ph.point(0.5, o.v, o.Z), p = cl((70 - Z) / (70 - o.Z * 1.5)); g.position.set(mix(a.x, b.x, p) + e * (k % 2 ? 7 : -7) * (o.haut ? 0.2 : 1), mix(a.y, (b.y * Z) / o.Z, p) + e * (o.haut ? 5 : 0), -Z); g.rotation.z = sin(t * 1.3 + k) * 0.02 })
      else { cx = t * o.vx; const sens = o.sens ?? -1; B.forEach((g, k) => { const u = t / MES - k, lg = g.nb > 1 ? 4.4 : 0; g.visible = u > -0.42 && u < 1.14; const x = (u < 0.06 ? mix(0.55, 11 + lg, pow(cl((0.06 - u) / (lg ? 0.32 : 0.46)), 1.5)) : u < 0.8 ? mix(0.55, -0.55, (u - 0.06) / 0.74) : -0.55 - pow((u - 0.8) / (lg ? 0.26 : 0.34), 1.7) * (11 + lg)) * (o.Z / 13); g.position.set(cx - sens * x, y + sin(t * 1.7 + k) * 0.06 + (o.bond ? abs(sin(x * 0.9)) * o.bond : 0), -o.Z); g.rotation.z = -sens * (u < 0.06 ? -0.08 * cl((0.06 - u) / 0.4) : u > 0.8 ? 0.08 * cl((u - 0.8) / 0.3) : 0) + sin(t * 1.9 + k) * 0.012 }) }
      B.forEach((g, k) => { if (g.visible) g.q.forEach((q) => q.anime(t, t - k * MES)) })
      J.debut(); const k = floor(t / MES), u = (t / MES) % 1; if (k < six.length) for (let i = 0; i < n; i++) { const a = i * 2.39996, r = (1.6 + 5.4 * sortie(u * 1.15)) * (0.55 + 0.6 * R1[i]), e = cl(1 - u * 1.25); J.pose(cx + cos(a) * r * 1.45 * (o.Z / 13), y + sin(a) * r * 0.8 * (o.Z / 13) - u * u * 1.2, -o.Z - 1.4, 0.26 * e * (o.Z / 13), null, 1, [u * 5 * R2[i], u * 6, i]) } J.fin()
      cadre(c, ph, { d: [cx, sin(t * 0.8) * 0.04, 0], z: o.z ?? 1.08, cy: o.cy ?? 0.5 })
    } }
  }
  t2(t) { const k = min(max(0, this.six.length - 1), floor(t / MES)), u = t - k * MES, i = this.six[k] || [], p = this.D.pays[i[0]]; if (!p) return; if (i.length > 1) return this.ensemble2(i, u); this.tx.T(p.nom, 960, 872, 146, { p: (u - 0.12) / 0.3, max: 1500 }); this.tx.T(`${this.mots.passage} ${k + 1} sur ${this.six.length}${p.artiste ? ', ' + p.artiste : ''}${p.titre ? `, « ${p.titre} »` : ''}`, 960, 986, 48, { f: 2, max: 1700, p: (u - 0.24) / 0.3 }) }

  // ═════ 4. Les invités, assis là où l'on s'assoit ici
  s3() {
    const V = this.V, o = { us: [0.3, 0.7], v: 0.62, l: 2.4, z: 1.45, photo: '04', ...V.invites }, { ph, S, vit } = this.lieu(o.photo, { zone: [-0.01, 0, 0, 0.01], oiseaux: false }), Z = 20, lg = Z / F, ht = lg / 1.5, gens = this.D.gens, n = o.us.length, NT = o.fixe ? 1 : max(1, Math.ceil(gens.length / n)), tx = this.tex(this.N[o.photo]), k0 = V.photos?.[o.photo]?.k ?? 1, X = (i) => { const b = o.fixe ? 0 : floor(i / n), m = b % 2, u = m ? 1 - o.us[n - 1 - (i % n)] : o.us[i % n]; return (b + u - 0.5) * lg }, Y = (v) => (0.5 - v) * ht
    for (let b = -1; b <= NT; b++) for (const av of o.avant ? [0, 1] : [0]) { const h = av ? 1 - o.avant : 1, g = new THREE.PlaneGeometry(lg, ht * h), u = g.attributes.uv; if (av) for (let i = 0; i < 4; i++) u.setY(i, u.getY(i) * h); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: tx, color: new THREE.Color(k0, k0, k0) })); m.scale.x = b % 2 ? -1 : 1; if (b % 2) m.material.side = 2; m.position.set(b * lg, av ? Y((1 + o.avant) / 2) : 0, av ? -Z + 0.6 : -Z); m.renderOrder = av ? 8 : 0; if (av) m.scale.multiplyScalar(1 - 0.6 / Z), (m.position.x *= 1 - 0.6 / Z), (m.position.y *= 1 - 0.6 / Z); S.add(m) }
    const hP = o.l * ht * 0.24, l = hP / 0.5527, G = gens.map((_, i) => { const p = this.passager(i, l), om = new THREE.Mesh(new THREE.PlaneGeometry(hP * 1.25, hP * 1.3), new THREE.MeshBasicMaterial({ map: P.halo(), color: '#000', transparent: true, opacity: 0.55, depthWrite: false })); p.position.set(X(i), Y(o.v) + hP * 0.5, -Z + 0.3); p.renderOrder = 4; om.position.set(X(i) + 0.1, Y(o.v) + hP * 0.45, -Z + 0.1); om.renderOrder = 3; S.add(om, p); return { p, om, y: p.position.y } }), J = new Semis(S, 40, this); this.g3 = { G, X, hP, Z, y: Y(o.v) }
    return { S, bl: 0.24, maj: (t, c) => {
      vit(t); const i = min(max(0, gens.length - 1), floor(t / 1.2)), u = t / 1.2 - i, x = o.fixe ? 0 : mix(X(max(0, i - 1)), X(i), i ? pas(u, 0, 0.26) : 1) + (0.3 * lg) / o.z
      G.forEach((g, k) => { const a = t - k * 1.2, e = rebond(a / 0.5), la = !o.fixe || floor(k / n) === floor(i / n); g.p.visible = g.om.visible = a > 0 && la; const [dx, dy, , m] = this.vol(cl(a / 0.6), k * 3 + 1, V.volGens ?? 'eclot'); g.p.scale.setScalar(max(0.001, m)); g.p.position.x = X(k) + dx * 0.25; g.p.position.y = g.y + dy * 0.25; g.p.rotation.z = (1 - e) * 0.16 + sin(t * 1.2 + k) * 0.008; g.p.material.uniforms.c.value.set('#fff0dc').multiplyScalar(k === i ? 1.04 : 0.78) })
      J.debut(); if (gens.length) for (let k = 0; k < 40; k++) { const a = k * 2.39996, e = cl(1 - (u - 0.1) * 1.5), r = hP * (0.5 + 0.9 * sortie(u * 1.6)) * (0.8 + 0.4 * R1[k]); if (u > 0.05) J.pose(X(i) + cos(a) * r, G[i].y + sin(a) * r * 0.85, -Z + 0.2, 0.34 * e, null, 1, [u * 4, u * 5, k]) } J.fin()
      cadre(c, ph, { d: [x, 0, 0], z: o.z, cy: o.cy ?? cl(o.v - 0.11 * o.l, 0.3, 0.7), cx: 0.5 })
    } }
  }
  t3(t) { const { G, X, hP, Z, y } = this.g3, c = this.teintes_; G.forEach((g, k) => { if (!g.p.visible) return; const [a, b] = this.proj(V3(X(k), y - hP * 0.02, -Z + 0.9)), i = min(G.length - 1, floor(t / 1.2)); if (a < -200 || a > 2120) return; const e = cl((t - k * 1.2 - 0.2) / 0.4); this.tx.T(this.D.gens[k].prenom, a, min(1000, b + 34), k === i ? 92 : 66, { p: e, max: 460, c: k === i ? undefined : c.creme }) }) }
  heure3(i, u) { return (i + u) * 1.2 }
  cotePhotos() { return { zone: { x: 740, y: 40, l: 1140, h: 890 }, role: [1860, 1010, 'd', 62] } }

  // ═════ 5. Le 12, en objets de la ville
  s4() {
    const V = this.V, o = { photo: '05', u: 0.5, v: 0.47, Z: 22, l: 1, ...V.douze }, { ph, S, vit } = this.lieu(o.photo, { faisceaux: true }), Pp = this.lettre('12', 4), E = o.Z * 0.056 * o.l, N = Pp.length, L = new Semis(S, N + 90, this), b = ph.point(o.u, o.v, o.Z), k0 = V.photos?.[o.photo]?.k ?? 1, g = V.objet.pas ?? 1
    return { S, bl: 0.34, maj: (t, c) => {
      vit(t); ph.u.k.value = k0 * mix(1, o.sombre ?? 0.55, pas(t, 1, 3.2)); L.debut()
      Pp.forEach(([x, y, k], i) => { const e = cl((t - 0.5 - R1[i] * 2.2 - k * 0.25) / 1.15), f = e >= 1 ? 1 + 0.06 * sin(t * 2.4 - x * 1.1) + 0.5 * Math.exp(-pow((t - 4.1) * 5 - x * 0.9, 2)) : 1; this.jeter1(L, e, i, b.x + x * E, b.y + y * E, b.z + 0.12 * sin(t * 1.4 + i), E * 0.27 * g * f, null, V.objet.eclat ?? 1, V.objet.tourne ? [0, sin(t * V.objet.tourne + i) * 0.55, 0] : null) })
      for (let i = 0; i < 90; i++) { const a = i * 2.39996 + t * 0.12, r = 5.8 + 5 * R2[i], e = pas(t, 3.5, 4.6); L.pose(b.x + cos(a) * r * 1.5, b.y + sin(a) * r * 0.75, b.z - 3 - R3[i] * 4, e * E * 0.2 * (0.5 + R1[i]), null, 0.9, [t * R1[i], t * R2[i], 0]) } L.fin()
      const [z, d] = interp(t, [[0, 1.3, 0.6], [3.4, 1.12, 0], [6.3, 1.08, -0.3]]); cadre(c, ph, { d: [sin(t * 0.5) * 0.15, 0, d], z, cy: o.cy ?? 0.5 })
    } }
  }
  t4(t) { this.tx.T('points, la soirée', 960, 990, 96, { p: (t - 3.7) / 0.6, c: this.teintes_.creme }) }

  // ═════ 6. Fin des votes : la ville se ferme
  s5() {
    const V = this.V, o = { photo: '06', genre: 'portes', ...V.stop }, { ph, S, vit } = this.lieu(o.photo), Z = 12, lg = (Z / F) * 1.25, ht = lg / 1.5, k0 = V.photos?.[o.photo]?.k ?? 1, dalle = (l, h, rx, ry) => { const g = new THREE.BoxGeometry(l, h, 0.5), u = g.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * rx, u.getY(i) * ry); return new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: this.mat12, color: o.c ?? '#ffffff', roughness: 0.7, emissive: o.c ?? '#ffffff', emissiveMap: this.mat12, emissiveIntensity: o.k ?? 0.12 })) }
    const M = [], n = 150, J = new Semis(S, n, this); let onde = null
    if (o.genre === 'portes') for (const s of [-1, 1]) { const m = dalle(lg / 2, ht, 0.9, 1.1); m.s = s; S.add(m); M.push(m) }
    else if (o.genre === 'herse') { const m = dalle(lg, ht, 1.8, 1.1); S.add(m); M.push(m) }
    else if (o.genre === 'lames') for (let i = 0; i < 9; i++) { const m = dalle(lg, ht / 9 + 0.02, 1.8, 0.13); m.i = i; S.add(m); M.push(m) }
    else { onde = new THREE.Mesh(new THREE.PlaneGeometry(lg, ht * 1.3, 90, 50), new THREE.ShaderMaterial({ transparent: true, side: 2, uniforms: { t: temps, m: { value: this.mat12 }, c: { value: C(o.c ?? '#1d7f96') }, e: { value: C(o.ecume ?? '#ffffff') } }, vertexShader: 'uniform float t;varying vec2 u;varying float h;void main(){u=uv;vec3 p=position;h=sin(p.x*.9+t*1.7)*.22+sin(p.x*2.1-t*2.3)*.1;p.y+=h*smoothstep(.3,1.,uv.y);p.z+=sin(p.x*.7+t)*.3+sin(uv.y*9.-t*2.)*.25;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}', fragmentShader: P.BRUIT + 'uniform float t;uniform sampler2D m;uniform vec3 c,e;varying vec2 u;varying float h;void main(){float n=fb(vec2(u.x*9.+t*.3,u.y*12.-t*1.3)),f=smoothstep(.90,1.,u.y+.07*n)+.5*smoothstep(.62,.72,n);vec3 k=c*(.35+.9*n)*mix(vec3(1.),texture2D(m,u*2.).rgb*1.4,.35);k=mix(k,e*(.7+.4*n),clamp(f,0.,1.));gl_FragColor=vec4(k,smoothstep(1.,.985,u.y+.03*n));}' })); S.add(onde) }
    return { S, bl: 0.26, maj: (t, c) => {
      vit(t); const e = pow(pas(t, 3.1, 5), 1.9), r = t > 5 ? Math.exp(-(t - 5) * 6) * abs(sin((t - 5) * 17)) : 0, f = e - r * 0.05; ph.u.k.value = k0 * mix(1, 0.6, e)
      M.forEach((m) => { if (o.genre === 'portes') m.position.set(m.s * (lg / 4 + (1 - f) * lg * 0.56), 0, -Z); else if (o.genre === 'herse') m.position.set(0, (1 - f) * ht * 1.05, -Z); else { const v = cl(f * 1.5 - (m.i / 9) * 0.5); m.position.set((m.i % 2 ? 1 : -1) * (1 - v) * lg * 1.05, (4 - m.i) * (ht / 9), -Z) } })
      if (onde) onde.position.set(0, mix(-ht * 1.35, -ht * 0.02, f), -Z)
      J.debut(); for (let i = 0; i < n; i++) { const a = t - 5 - R4[i] * 0.1; if (a < 0 || a > 3) { const u = (i / n + t * 0.02) % 1, p = ph.point(u, 0.2 + 0.6 * R2[i], 15 + R3[i] * 8); if (t < 5 && i < 60) J.pose(p.x, p.y + sin(t + i) * 0.1, p.z, 0.22 * (1 - e), null, 1, [t * R1[i], t, 0]); continue } J.pose((R1[i] - 0.5) * 11 * (1 + a * 0.6), -1.5 + (2 + R2[i] * 6) * a - 4.6 * a * a + (R3[i] - 0.5) * 5, -Z + 0.8 + R3[i] * 2, 0.24 * (0.6 + R4[i]), null, 1, [a * 5 * R1[i], a * 6, i]) } J.fin()
      const s = t > 5 && t < 5.6 ? 0.05 * Math.exp(-(t - 5) * 6) : 0; cadre(c, ph, { d: [sin(t * 61) * s, cos(t * 57) * s, 0], z: mix(1.1, 1.18, pas(t, 0, 10)), cy: 0.5 })
    } }
  }
  t5(t) { const c = this.teintes_, X = 960, x = this.x, l = this.tx.T('Europe,', X, 220, 116, { p: (t - 0.8) / 0.5, q: t > 1.9 ? 0.35 : 0, c: c.creme }); if (t > 1.5 && l) { x.strokeStyle = '#ff3b30'; x.lineWidth = 15; x.lineCap = 'round'; x.beginPath(); x.moveTo(X - l / 2 - 24, 232); x.lineTo(X - l / 2 - 24 + (l + 48) * pas(t, 1.5, 1.9), 206); x.stroke() } this.tx.T('euh… LE SALON,', X, 372, 124, { p: (t - 2.4) / 0.5, c: c.or }); this.tx.T('STOP VOTING NOW!', X, 620, 186, { p: (t - 5) / 0.4, an: 'zoom', max: 1680 }) }

  // ═════ 7. Le jury : un objet par point, sur le grand mur nu
  s6() {
    const V = this.V, D = this.D, o = { r: [0.12, 0.14, 0.88, 0.86], op: 0.8, photo: '08', ...V.jury }, { ph, S, vit } = this.lieu(o.photo, { oiseaux: false, air: 'sans' }), Z = 24, a = ph.point(o.r[0], o.r[1], Z), b = ph.point(o.r[2], o.r[3], Z), LB = b.x - a.x, HB = a.y - b.y, pn = new THREE.Mesh(new THREE.PlaneGeometry(LB, HB), new THREE.MeshBasicMaterial({ color: o.c ?? this.teintes_.enc, transparent: true, opacity: o.op, depthWrite: false })); pn.position.set((a.x + b.x) / 2, (a.y + b.y) / 2, -Z); pn.renderOrder = 2; S.add(pn)
    const L = new Semis(S, D.pays.reduce((n, p) => n + p.jury, 0), this), RG = max(13, Math.ceil(D.pays.length / 2)), Y0 = a.y - HB * 0.13, PR = (HB * 0.84) / RG, Y = (r) => Y0 - (r + 0.5) * PR, LC = LB / 2, XC = [a.x + LB * 0.02, a.x + LB * 0.51], mj = max(16, ...D.pays.map((p) => p.jury)), dl = (LC * 0.40) / mj; this.g6 = { XC, Y, ZB: -Z, RG, PR, LC, yt: a.y - HB * 0.066, xm: (a.x + b.x) / 2 }; L.m.renderOrder = 4
    return { S, bl: 0.2, maj: (t, c) => {
      vit(t); L.debut(); D.pays.forEach((p, i) => { const r = this.rang6(i, t), cc = r < RG - 0.5 ? 0 : 1, y = Y(cc ? r - RG : r), x0 = XC[cc] + LC * 0.45, v = p.jury * sortie((t - 0.5 - (i % 7) * 0.12) / 2.1), top = D.ordreJury.indexOf(i) < 5 && t > 5; for (let k = 0; k < p.jury; k++) { const e = cl(v - k); if (e <= 0) break; const s = min(PR * 0.62, max(dl * 1.05, PR * 0.4)) * (V.objet.pas ?? 1); L.pose(x0 + (k + 0.5) * dl, y + (1 - e) * PR * 1.6, -Z + 0.12 + k * 0.0015, s * rebond(e), null, top ? 1.25 : 0.82, null) } }); L.fin()
      const [d, z, cx, cy] = interp(t, [[0, 0, 1.5, 0.40, 0.38], [3, 0, 1.28, 0.46, 0.46], [7.2, 0, o.z ?? 1.1, 0.5, o.cy ?? 0.5], [13, 0, (o.z ?? 1.1) * 1.02, 0.5, o.cy ?? 0.5]]); cadre(c, ph, { d: [d, 0, 0], z, cx, cy })
    } }
  }
  t6(t) {
    const { XC, Y, ZB, RG, PR, LC, yt, xm } = this.g6, D = this.D, c = this.teintes_, px = abs(this.proj(V3(0, 1, ZB))[1] - this.proj(V3(0, 0, ZB))[1]) * PR, tt = this.proj(V3(xm, yt, ZB)); this.tx.T('Le jury a parlé', tt[0], tt[1], px * 1.25)
    D.pays.forEach((p, i) => { const r = this.rang6(i, t), cc = r < RG - 0.5 ? 0 : 1, y = Y(cc ? r - RG : r), q = (f) => this.proj(V3(XC[cc] + LC * f, y, ZB)), a = q(0.04); if (a[1] < -40 || a[1] > 1120) return; const b = q(0.085), f = q(cc ? 0.93 : 0.94), n2 = q(0.44), top = D.ordreJury.indexOf(i) < 5 && t > 5, v = Math.round(p.jury * sortie((t - 0.5 - (i % 7) * 0.12) / 2.1)); this.tx.puce(p.code, a[0], a[1], px * 0.54); this.tx.T(p.nom, b[0], b[1], px * 0.66, { al: 'g', f: 2, max: n2[0] - b[0] - 8, c: top ? c.or : c.creme }); this.tx.T(String(v), f[0], f[1], px * 0.74, { al: 'd', f: 2, c: top ? c.or : c.creme }) })
  }

  // ═════ 8. Le public : pays après pays, les points s'empilent
  s7() {
    const V = this.V, D = this.D, o = { photo: '09', forme: 'mur', Z: 22, u: 0.36, v: 0.30, l: 5.4, ...V.public }, { ph, S, vit } = this.lieu(o.photo, { libre: o.bas ?? 0.84 }), appel = D.appels, ra = new Map(appel.map((i, k) => [i, k]))
    this.ap7 = appel; this.et7 = (i, t) => { const j = min(appel.length - 1, floor(t / 4.1)), u = t - j * 4.1, r = ra.get(i) ?? -1, p = D.pays[i]; if (i === D.dernier || r > j || r < 0) return p.jury; if (r < j) return p.total; return p.jury + p.pub * cl((u - 0.7) / 1.7) }
    const mx = max(1, ...D.pays.map((p) => p.total)), L = new Semis(S, mx * 2 + 4, this), e0 = o.Z / 22, dr = appel.map((i, k) => { const g = this.porte(D.pays[i].code, o.l * e0, k); g.visible = false; S.add(g); return g }), b = ph.point(o.u, o.v, o.Z), bas = ph.point(o.u, o.bas ?? 0.84, o.Z).y, lgT = 12.6 * e0, htT = max(1.5, b.y - o.l * 0.5 * e0 - bas - 0.3), g = V.objet.pas ?? 1
    // la taille d'une case : tout le monde tient, même le plus haut total
    const ho = this.hob, E = min(0.95 * e0, sqrt((lgT * htT * (o.forme === 'mur' ? 0.92 : 0.5)) / mx / ho)), nc = max(3, floor(lgT / E)), place = o.forme === 'mur' ? (k) => [b.x + ((k % nc) - (nc - 1) / 2) * E, bas + (floor(k / nc) + 0.5) * E * ho, 0]
      : o.forme === 'couronne' ? (k) => { let r = 0, n = 0, c = 0; while (k >= c + (n = floor((TAU * (o.l * 0.66 * e0 + r * E)) / (E * 1.02)))) { c += n; r++ } const a = ((k - c) / n) * TAU - PI / 2 + r * 0.2, q = o.l * 0.66 * e0 + r * E; return [b.x + cos(a) * q * 1.12, b.y + sin(a) * q * 0.86, -0.4] }
        : (k) => { const n = nc, r = floor(k / n), w = n - (r % 2), x = (k % n) - (w - 1) / 2; return [b.x + x * E * (1 - r * 0.035), bas + (r * 0.8 + 0.5) * E * ho, (R1[k] - 0.5) * 0.5] }
    return { S, bl: 0.3, maj: (t, c) => {
      vit(t); const j = min(appel.length - 1, floor(t / 4.1)), u = t - j * 4.1, i = appel[j]; L.debut()
      if (i !== undefined) { const p = D.pays[i]; for (const [q, v] of [[j, u], [j - 1, u + 4.1]]) { if (q < 0 || v > 4.7) continue; const P_ = D.pays[appel[q]], fuite = pas(v, 4.05, 4.7), N = q === j ? P_.total : P_.total; for (let k = 0; k < N; k++) { const d = k < P_.jury ? 0.1 + (k / max(1, P_.jury)) * 0.5 : 0.7 + ((k - P_.jury) / max(1, P_.pub)) * 1.7, e = cl((v - d + 0.5) / 0.55); if (e <= 0) break; const [x, y, z] = place(k), a = v - d; this.jeter1(L, e, k, x, y - fuite * fuite * 13, b.z + z, E * 0.92 * g, k < P_.jury ? null : this.V.objet.public ?? null, a > 0 && k >= P_.jury ? 1 + 0.9 * Math.exp(-a * 5) : 0.9, V.objet.tourne ? [0, sin(t * V.objet.tourne + k) * 0.55, 0] : null) } } void p }
      L.fin(); dr.forEach((q, k) => { const v = t - k * 4.1; q.visible = v > -0.35 && v < 4.5; if (!q.visible) return; const e = cl((v + 0.35) / 0.8), [a, h, d, m] = this.vol(e, k * 9 + 4, V.volPorteurs ?? V.vol), s = pas(v, 3.8, 4.45); q.position.set(b.x + a * 0.8, b.y + h * 0.8 + s * 10, b.z + 0.8 + min(d, 6)); q.scale.setScalar(max(0.001, m)); q.rotation.z = sin(t * 1.1 + k) * 0.02; q.anime(t, v) })
      cadre(c, ph, { d: this.derive(t, 0.2), z: 1.07, cy: o.cy ?? 0.5 })
    } }
  }
  t7(t) {
    const D = this.D, K = this.teintes_, j = min(this.ap7.length - 1, floor(t / 4.1)), u = t - j * 4.1, a = this.ap7[j], p = D.pays[a], e = so(u, 0.1, 0.6), q = pas(u, 3.85, 4.1); if (!p) return; const X0 = 1380 + (1 - e) * 560 + q * 560, cx = X0 + 231
    this.panneau(this.x, X0, 80, 462, 920, 18); this.tx.puce(p.code, cx, 250, 210); this.ecrit(p.nom, cx, 440, 84, '#fff', 390); this.ecrit(String(Math.round(this.et7(a, t))), cx, 606, 236, K.or, 390); this.ecrit(D.avecJury ? `${p.jury} du jury + ${p.pub} du public` : `${p.pub} du public`, cx, 742, 40, K.creme, 390, F2, 600)
    if (u > 2.4) { const n = p.douze.length, r = min(58, 190 / max(3, n) / 1.05); p.douze.forEach((v, i) => this.tx.visage(v, cx + (i - (n - 1) / 2) * r * 2.2, 866, r, rebond((u - 2.4 - i * 0.12) / 0.4), '#fff', K.or)) }
  }

  // ═════ 9. Compte à rebours : un chiffre par seconde
  /** Derrière le logo, le nombre de pays, la photo de l'apéro : le lieu, et ses objets dans l'air. */
  s12() {
    const V = this.V, o = V.fond ?? {}, { ph, S, vit } = this.lieu(o.photo ?? V.nuit ?? '10'), n = 70, L = new Semis(S, n, this)
    return { S, bl: 0.3, maj: (t, c) => { vit(t); L.debut(); for (let i = 0; i < n; i++) { const Z = 11 + R1[i] * 16, h = (((R2[i] + t * (o.sens ?? -0.012) * (0.6 + R3[i])) % 1) + 1) % 1, p = ph.point(R4[i] * 1.1 - 0.05 + 0.01 * sin(t * 0.5 + i), h * 1.1 - 0.05, Z); L.pose(p.x, p.y, p.z, Z * 0.014 * (0.6 + R3[i]), null, 0.9, [t * 0.3 * R1[i] + i, t * 0.4 * R2[i], sin(t * 0.6 + i) * 0.3]) } L.fin(); cadre(c, ph, { d: this.derive(t, 0.3), z: 1.1 + 0.03 * sin(t * 0.17), cy: o.cy ?? 0.5 }) } }
  }
  t12() {}
  s8() {
    const V = this.V, o = { photo: '07', u: 0.5, v: 0.47, Z: 20, l: 1, z: [1.06, 1.5], n: 3, ...V.rebours }, { ph, S, vit } = this.lieu(o.photo), ch = [5, 4, 3, 2, 1, 0].map((k) => this.lettre(String(k), o.n)), N = max(...ch.map((q) => q.length)), L = new Semis(S, N, this), k0 = V.photos?.[o.photo]?.k ?? 1, lu = P.eclat(this.teintes_.or, 0.5, o.Z * 0.9); S.add(lu)
    return { S, bl: 0.32, maj: (t, c) => {
      vit(t); const k = min(5, floor(t)), v = t - k, A = ch[k], B = ch[max(0, k - 1)], z = mix(o.z[0], o.z[1], (k + pas(v, 0, 0.45)) / 6), cx_ = o.cx ?? 0.5, cy_ = o.cy ?? 0.5, b = ph.point(cx_ + (o.u - cx_) / z, cy_ + (o.v - cy_) / z, o.Z), E = (o.Z * 0.064 * o.l) / z; lu.position.set(b.x, b.y, b.z - 1.5); ph.u.k.value = k0 * (o.sombre ?? 0.6) * (1 + 0.25 * Math.exp(-v * 5)); lu.material.opacity = 0.35 + 0.6 * Math.exp(-v * 4); L.debut()
      for (let i = 0; i < N; i++) { const a = A[i % A.length], d = B[i % B.length], e = k ? pas(v, R1[i] * 0.14, 0.26 + R1[i] * 0.14) : pas(t, -0.1 + R1[i] * 0.1, 0.3), vu = i < A.length, s = vu ? 1 : 1 - e; if (!vu && !k) continue; const h = sin(e * PI), x = mix(k ? d[0] : a[0] * 2, a[0], e), y = mix(k ? d[1] : a[1] - 8, a[1], e); L.pose(b.x + (x + h * (R2[i] - 0.5) * 3) * E, b.y + (y + h * (R3[i] - 0.5) * 3) * E, b.z + h * 2, E * (1.1 / o.n) * (V.objet.pas ?? 1) * s * (1 + 0.12 * Math.exp(-v * 5)), o.c ?? null, (V.objet.eclat ?? 1) * (1 + 0.5 * Math.exp(-v * 4)), [h * 3 * R1[i], h * 4 + (V.objet.tourne ? sin(t * V.objet.tourne + i) * 0.55 : 0), h * 2]) } L.fin()
      cadre(c, ph, { d: [0, 0, 0], z, cy: cy_, cx: cx_ })
    } }
  }
  t8(t) { const f = t > 4.9; this.tx.T(f ? this.mots.tous : 'La révélation approche', 960, 1000, 70, { p: f ? (t - 4.9) / 0.4 : (t - 0.3) / 0.5, c: this.teintes_.creme, max: 1700 }) }

  // ═════ 10. La remontée : on s'élève, ou on avance, devant les autres
  s9() {
    const V = this.V, D = this.D, o = { mode: 'haut', photo: '05', Z: 15, l: 3.3, ...V.remontee }, loin = o.mode === 'loin', { ph, S, vit } = this.lieu(o.photo), eux = (this.eux9 = D.devant.map((i, k) => { const q = this.porte(D.pays[i].code, o.l * 0.74, k + 1); S.add(q); return q })), moi = (this.moi9 = this.porte(D.pays[D.dernier]?.code ?? 'fr', o.l, 0)), n = 80, L = new Semis(S, n, this), ax = o.axe ?? [0.5, 0.5], EC = 4.6, c0 = ph.point(0.41, loin ? o.v ?? 0.6 : 0.5, o.Z); S.add(moi)
    return { S, bl: 0.3, maj: (t, c) => {
      vit(t); let po = 0, w = 0; for (let j = -6; j <= 6; j++) { const g = Math.exp((-j * j) / 12); po += this.tx.position(this.tx.score(max(0, t + j * 0.09))) * g; w += g } po /= w
      const va = this.tx.score(t + 0.3) - this.tx.score(max(0, t - 0.3)); // avant le départ, la liste « À rattraper » est à gauche : on attend à droite, seul
      const at = 1 - pas(t, -0.5, 0.5); moi.position.set(c0.x + at * o.Z * 0.19 + sin(t * 1.1) * 0.12, c0.y + sin(t * 1.5) * 0.08, c0.z); moi.rotation.z = sin(t * 1.3) * 0.02; moi.anime(t)
      eux.forEach((q, k) => { const a = k + 1 - po, s = k % 2 ? 1 : -1, pa = cl(-a * 1.3); q.visible = a < (loin ? 7 : 2.6) && a > -1.1 && at < 0.98; if (!q.visible) return; q.scale.setScalar(1 - at); if (loin) { const Z = a > 0 ? o.Z + 1.5 + a * 11 : o.Z + 1.5 + a * 9, A_ = ph.point(ax[0], ax[1], 1), y = ((c0.y / o.Z) * (1 - cl((Z - o.Z) / 60)) + A_.y * cl((Z - o.Z) / 60)) * Z; q.position.set(A_.x * (Z - o.Z) * 0.85 + c0.x + s * (3.9 + pa * 4), y + pa * 1.5, -max(3, Z)) } else q.position.set(c0.x + s * (3.35 + pa * 1.4), c0.y + a * EC, c0.z - 1); q.rotation.z = sin(t * 0.9 + k) * 0.02 + s * pa * 0.25; q.anime(t + k) })
      L.debut(); for (let i = 0; i < n; i++) { const f = (((t * (0.5 + 0.5 * R1[i]) + R2[i]) % 1) + 1) % 1, a = R3[i] * TAU, e = cl(0.25 + va * 0.25); L.pose(moi.position.x + cos(a) * (o.l * 0.45 + f * 0.9), moi.position.y - (loin ? 0 : 1) * (o.l * 0.3 + f * 6) + (loin ? sin(a) * (o.l * 0.4 + f) : 0), moi.position.z + (loin ? f * 7 - 2 : sin(a) * 0.8 - 0.6), 0.2 * (1 - f) * e * (V.objet.pas ?? 1), null, 1.1, [f * 5, f * 6, i]) } L.fin()
      const q = cl(t / 14.65); cadre(c, ph, loin ? { d: this.derive(t, 0.1), z: 1.08 + q * 0.3, cy: o.cy ?? 0.52 } : { d: this.derive(t, 0.1), z: 1.34, cy: mix(o.de ?? 0.62, o.a ?? 0.38, pas(q, 0, 1)) })
    } }
  }
  t9(t) {
    const D = this.D, K = this.teintes_, s = this.tx.score(t), p = D.pays[D.dernier], mx_ = this.proj(this.moi9.position); this.eux9.forEach((q, k) => { if (!q.visible) return; const g = D.pays[D.devant[k]], e = (this.V.remontee?.l ?? 3.3) * 0.74, a = this.proj(V3(q.position.x, q.position.y - e * 0.52, q.position.z)), h = this.proj(V3(q.position.x, q.position.y, q.position.z)), px = abs(a[1] - h[1]) * 0.42, Y = a[1] + px * 0.5; if (!a[2] || (q.position.z < this.moi9.position.z - 0.5 && abs(a[0] - mx_[0]) < 250 && abs(Y - mx_[1]) < 230) || Y < 50 || px < 25 || (a[0] > 1180 && Y > 590) || Y > 1040) return; const f = s > g.total ? '#a9b6cf' : K.creme; this.tx.T(g.nom, a[0], Y, min(58, px), { c: f, max: 380 }); this.tx.T(String(g.total), a[0], Y + min(64, px * 1.08), min(74, px * 1.25), { c: s > g.total ? '#a9b6cf' : K.or }) })
    const tete = D.pays[D.gagne ? D.classement[1] ?? D.classement[0] : D.classement[0]].total, n = tete + 1 - s, fini = t > 13.2; this.tx.T(p.nom, 1560, 690, 84, { max: 640 }); this.tx.T(String(s), 1560, 838, 220, { c: K.or }); this.tx.T(D.gagne ? (n > 0 ? `encore ${n} pour gagner` : 'en tête !') : fini ? 'Arrêt avant la tête' : `encore ${max(1, n)} pour gagner`, 1560, 976, 50, { f: 2 })
  }

  // ═════ 11. Le vainqueur : son drapeau se compose, objet après objet, et le jour change
  s10() {
    const V = this.V, D = this.D, g = D.pays[this.elu()], hote = D.hote >= 0, o = { Z: 21, v: 0.612, l: 10.6, nx: 44, ...V.vainqueur }, { ph, S, vit } = this.lieu(V.nuit ?? '10', { avec: V.jour ?? '11', faisceaux: true, libre: 0.84 }), nx = o.nx, ho = this.hob, ny = Math.round((nx * 0.75) / ho), co = this.grille(g.code, nx, ny), N = nx * ny, L = new Semis(S, N + 160, this), E = o.l / nx, b = ph.point(0.5, o.v, o.Z), pa = (V.objet.pas ?? 1) * (V.objet.serre ?? 1.06)
    return { S, bl: 0.3, maj: (t, c) => {
      vit(t); ph.u.mi.value = hote ? 0 : pas(t, 1.3, 4); L.debut()
      for (let i = 0; i < N; i++) { const x = i % nx, y = floor(i / nx), d = 0.05 + (x / nx) * 0.7 + R1[i] * 0.75, e = cl((t - d) / 0.75), on = sin(x * 0.27 - t * 3.1) * 0.34 + sin(x * 0.13 + y * ho * 0.21 - t * 1.7) * 0.22, a = (x / nx) * 0.8 + 0.2, om = 0.94 + 0.2 * cos(x * 0.27 - t * 3.1) * a; this.jeter1(L, e, i, b.x + (x - (nx - 1) / 2) * E, b.y - (y - (ny - 1) / 2) * E * ho + on * 0.2 * a, b.z + on * a, E * pa, co[i], om * (V.objet.eclat ?? 1), null) }
      for (let i = 0; i < 160; i++) { const a = t - 2.1 - R1[i] * 1.5; if (a < 0) continue; const p = ph.point(R2[i], -0.1 + a * (0.16 + 0.1 * R3[i]), o.Z - 5 - R4[i] * 6); L.pose(p.x + sin(a * 2 + i) * 0.3, p.y, p.z, 0.15 + 0.1 * R3[i], null, 1.1, [a * 3 * R1[i], a * 4, i]) } L.fin()
      cadre(c, ph, { d: [0, 0.05, -t * 0.12], z: mix(1.18, 1.06, pas(t, 0, 5)), cy: o.cy ?? 0.5 })
    } }
  }
  t10(t) { const g = this.D.pays[this.elu()], h = this.D.hote >= 0; this.tx.T(g.nom, 960, 148, 190, { p: (t - (h ? 0.1 : 0.5)) / 0.4, an: 'zoom', max: 1640 }); this.tx.T(h ? 'le pays hôte' : `remporte la soirée avec ${g.total} points`, 960, 272, 64, { p: (t - 1.2) / 0.5, f: 2, c: '#fff' }) }

  // ═════ 12. Le podium : chacun en haut de ses points
  s11() {
    const V = this.V, D = this.D, o = { Z: 22, bas: 0.80, ...V.podium }, { ph, S, vit } = this.lieu(V.nuit ?? '10', { avec: V.jour ?? '11', faisceaux: true, libre: 0.84 }); ph.u.mi.value = 1; const X = [0, -6.9, 6.9], HT = [4.3, 3.0, 2.3], TA = [6.2, 3.2, 1.1], LG = [5.0, 4.3, 4.3], b0 = ph.point(0.5, o.bas, o.Z), cl_ = [0, 1, 2].filter((r) => D.classement[r] !== undefined), T = cl_.map((r) => D.pays[D.classement[r]].total), L = new Semis(S, T.reduce((a, b) => a + b, 0) + 220, this), g = V.objet.pas ?? 1
    const B = (this.b11 = cl_.map((r) => { const q = this.porte(D.pays[D.classement[r]].code, LG[r], r); S.add(q); q.lb = LG[r] * 0.92; q.e = min(0.8, sqrt((q.lb * HT[r]) / max(1, T[r]) / this.hob)); q.nc = max(1, floor(q.lb / q.e)); q.h = Math.ceil(T[r] / q.nc) * q.e * this.hob; return q })); this.z11 = b0.z
    return { S, bl: 0.26, maj: (t, c) => {
      vit(t); L.debut(); B.forEach((q, r) => { const a = t - TA[r] + 1.5, h = cl(a / 1.5); for (let k = 0; k < T[r]; k++) { const e = cl((a - (k / T[r]) * 1.1) / 0.45); if (e <= 0) break; this.jeter1(L, e, k, X[r] + ((k % q.nc) - (q.nc - 1) / 2) * q.e, b0.y + (floor(k / q.nc) + 0.5) * q.e * this.hob, b0.z, q.e * 0.94 * g, null, 1, null) } const v = cl((t - TA[r] + 0.25) / 0.7), [dx, dy, dz, m] = this.vol(v, r * 9 + 5, V.volPorteurs ?? V.vol); q.visible = v > 0 && h > 0; q.position.set(X[r] + dx * 0.6, b0.y + q.h + LG[r] * (V.assise ?? 0.44) + dy * 0.6 + sin(t * 1.2 + r * 2) * 0.03, b0.z + 0.2 + min(dz, 5)); q.scale.setScalar(max(0.001, m)); q.anime(t + r, t - TA[r]) })
      for (let i = 0; i < 220; i++) { const a = t - 7.2 - R1[i] * 3; if (a < 0) continue; const f = (a * (0.1 + 0.06 * R3[i])) % 1.15, p = ph.point(R2[i], f - 0.08, 12 + R4[i] * 9); L.pose(p.x + sin(a * 1.7 + i) * 0.3, p.y, p.z, 0.16 + 0.1 * R3[i], null, 1.1, [a * 3 * R1[i], a * 4, i]) } L.fin()
      const [x, z] = interp(t, [[0, 0.5, 1.12], [6.4, 0, 1.08], [9.4, 0, 1.05], [13.35, -0.3, 1.07]]); cadre(c, ph, { d: [x, 0.05, 0], z, cy: o.cy ?? 0.5 })
    } }
  }
  t11(t) { const D = this.D, K = this.teintes_, x = this.x; [[0, 6.2], [1, 3.2], [2, 1.1]].forEach(([r, ta]) => { if (!this.b11[r]) return; const p = D.pays[D.classement[r]], u = t - ta - 0.3; if (u < 0) return; const [X] = this.proj(V3([0, -6.9, 6.9][r], 0, this.z11)), e = rebond(u / 0.5), Y = r ? 966 : 954, l = r ? 440 : 530, h = r ? 160 : 186; x.save(); x.translate(X, Y); x.scale(1, max(0.01, e)); this.panneau(x, -l / 2, -h / 2, l, h, 16); x.fillStyle = r ? K.creme : K.or; x.beginPath(); x.roundRect(-l / 2 + 9, -h / 2 + 9, h * 0.64, h - 18, 8); x.fill(); this.ecrit(String(r + 1), -l / 2 + 9 + h * 0.32, h * 0.02, h * 0.66, K.enc, h * 0.5); const x0 = -l / 2 + 9 + h * 0.64, cx = (x0 + l / 2 - 9) / 2, m = l / 2 - 9 - x0 - 30; this.ecrit(p.nom, cx, -h * 0.19, h * 0.33, '#fff', m); this.ecrit(String(Math.round(p.total * cl((t - ta - 0.3) / 1.1))), cx, h * 0.22, h * 0.48, K.or, m, F2); x.restore() }) }

  // ═════ Passage d'un moment à l'autre, dans la matière de la ville
  passage(t) {
    const p = cl(t / 0.7); if (p >= 0.999) return
    const x = this.x, f = p < 0.45 ? pow(p / 0.45, 1.5) : p < 0.52 ? 1 : pow(1 - (p - 0.52) / 0.48, 1.6), im = this.A.photos[this.N[this.V.grain ?? 12]], av = p < 0.5, c = this.V.voile ?? this.teintes_.enc, fond = (X, Y, l, h) => { x.drawImage(im, 0, 0, im.naturalWidth || im.width, im.naturalHeight || im.height, X, Y, l, h); x.globalAlpha *= 0.45; x.fillStyle = c; x.fillRect(X, Y, l, h) }
    if (av) x.drawImage(this.avant, 0, 0, W, H)
    const g = this.V.passage ?? 'volets'; x.save(); x.beginPath()
    if (g === 'volets') { x.rect(0, 0, 960 * f + 1, H); x.rect(W - 960 * f - 1, 0, 960 * f + 1, H) }
    else if (g === 'iris') { const r = 1110 * (1 - f); x.rect(0, 0, W, H); x.arc(960, 540, max(0.1, r), 0, TAU, true) }
    else if (g === 'vague') { const y = av ? H * (1 - f) - 60 * f : -80, b = av ? H : H * f; x.moveTo(0, b); for (let X = 0; X <= W; X += 48) x.lineTo(X, y + 44 * sin(X / 130 + t * 12) + 22 * sin(X / 61)); x.lineTo(W, b); if (!av) for (let X = W; X >= 0; X -= 48) x.lineTo(X, b + 44 * sin(X / 130 + t * 12)); x.closePath() }
    else if (g === 'damier') { const s = 120; for (let j = 0; j < 9; j++) for (let i = 0; i < 16; i++) { const k = cl(f * 1.7 - R1[i * 9 + j] * 0.7) * s * 0.51; if (k > 0) x.rect(i * s + 60 - k, j * s + 60 - k, 2 * k, 2 * k) } }
    else if (g === 'bandes') for (let i = 0; i < 8; i++) { const l = W * cl(f * 1.5 - i * 0.0625); x.rect(i % 2 ? W - l : 0, i * 135, l, 136) }
    else if (g === 'rideau') x.rect(0, 0, W, H * f + 1)
    else if (g === 'diagonale') { const k = (W + 700) * f; x.moveTo(0, 0); if (av) { x.lineTo(k, 0); x.lineTo(k - 700, H); x.lineTo(0, H) } else { x.moveTo(W, 0); x.lineTo(W - k + 700, 0); x.lineTo(W - k, H); x.lineTo(W, H) } x.closePath() }
    else if (g === 'eventail') { const a = PI * f * 1.02; x.moveTo(960, 1300); x.arc(960, 1300, 1700, PI, PI + a); x.closePath() }
    else x.rect(0, 0, W, H)
    if (g === 'brume') { x.globalAlpha = f } x.clip(); fond(0, 0, W, H); x.restore()
  }
}
export { THREE, V3, C, P, VOLS, pl }
Ville.prototype.semis = function (S, n) { return new Semis(S, n, this) }
