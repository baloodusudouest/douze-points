// 1.79 : la soirée jouée par un monde tout en 3D. Un monde (un fichier de ce dossier) donne son décor, ses lampes, ses caméras, son objet (un
// point) et la façon de ranger ces objets ; ici, les douze moments et la vraie soirée (../donnees.js) : mêmes appels que les autres décors
// (../index.js) : charger, rendu, textes, garder, passage. Une seule scène 3D sert à tous les moments.
import { THREE, R1, PI, abs, cl, floor, max, min, mix, pas, pow, rvb, sin, sortie } from '../outils.js'
import { Plateau } from './plateau.js'
import { TextesMonde } from './textes.js'
import { S, T as TAS, imageForme, pix, texteForme } from './formes.js'

const W = 1920, H = 1080, MES = 1.697, UN = 4.1
// le numéro d'un moment pour les décors et leurs caméras (les maquettes en avaient seize)
const PLAN = [1, 2, 3, 4, 5, 7, 8, 9, 10, 12, 13, 14, 0], LEVEE = 11
const DUREE = [13, 10, 9, 9, 6.3, 10, 13, 99, 6, 14.65, 5, 13.4, 30]
const ENERGIE = [0.5, 0.7, 0.8, 0.62, 0.5, 0.55, 0.62, 0.66, 0.7, 0.85, 1, 0.85, 0.5]
/** Où se pose le texte, et de combien le sujet lui laisse la place. */
const MISES = {
  bas: { vue: [0, -0.155], x: 960, y: 866, al: 'c' }, gauche: { vue: [0.215, 0], x: 110, y: 500, al: 'g' }, droite: { vue: [-0.215, 0], x: 1810, y: 500, al: 'd' },
  basg: { vue: [0.06, -0.11], x: 110, y: 838, al: 'g' }, basd: { vue: [-0.06, -0.11], x: 1810, y: 838, al: 'd' }, haut: { vue: [0, 0.14], x: 960, y: 125, al: 'c' }, hautg: { vue: [0.05, 0.13], x: 110, y: 135, al: 'g' },
}
const pluriel = (n, mot) => `${n} ${mot}${n > 1 ? 's' : ''}`
const lin = (c) => ((c /= 255) <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4))
/** Les couleurs d'un drapeau, sur la grille que lisent les formes. */
function lirePixels(image) {
  const c = document.createElement('canvas'); c.width = 60; c.height = 45
  const g = c.getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high'; g.drawImage(image, 0, 0, 60, 45)
  const d = g.getImageData(0, 0, 60, 45).data, f = new Float32Array(60 * 45 * 3)
  for (let j = 0; j < 60 * 45; j++) for (let k = 0; k < 3; k++) f[j * 3 + k] = lin(d[j * 4 + k])
  return f
}
function texture(image, x, y, l, h, cote) {
  const c = document.createElement('canvas'); c.width = c.height = cote
  const g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(image, x, y, l, h, 0, 0, cote, cote)
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.garder = true
  return t
}
/** Un visage est en haut d'un portrait : on garde le haut plutôt que le milieu. */
const carre = (i) => { const l = i.naturalWidth || i.width, h = i.naturalHeight || i.height, s = min(l, h); return [i, (l - s) / 2, (h - s) * 0.25, s, s, 512] }

export class Regie {
  constructor(g, d, A, o, monde) {
    Object.assign(this, { g, A, W: monde, formes: new Map(), dr: {}, tp: [], ecrits: [] })
    this.P = new Plateau(g, { ...o, reflets: (o.largeur ?? 1280) > 500 })
    this.x = d.getContext('2d'); this.tx = new TextesMonde(this.x, A, monde.typo)
    this.R = this.P.r; this.cam = this.P.cam
    this.E = { ancre: [0, 6, 0], cam: [], vue: [0, 0], cadres: [], kC: new THREE.Color(), k2: new THREE.Color() }
    this.P.charger(monde)
    this.une = { S: this.P.scene }; this.sc = Array(13).fill(this.une)
    this.avant = document.createElement('canvas'); this.avant.width = 960; this.avant.height = 540
  }
  get L() { return this.P.L }
  taille(l) { this.P.taille(l) }
  scene() { return this.une }
  detruire() { this.jeter(); this.P.detruire() }
  jeter() { for (const t of [...Object.values(this.dr), ...this.tp]) t.dispose(); this.dr = {}; this.tp = [] }

  charger(D, A = {}) {
    Object.assign(this.A, A); this.D = this.tx.D = D; this.jeter(); this.formes.clear(); this.tx.sprites.clear()
    for (const c of new Set(D.pays.map((p) => p.code))) { const i = this.A.drapeaux[c]; if (i) { pix[c] = lirePixels(i); this.dr[c] = texture(i, i.width / 8, 0, i.width * 0.75, i.height, 256) } }
    pix.fr ??= new Float32Array(60 * 45 * 3).fill(0.5)
    this.tp = D.gens.map((v, k) => { const b = this.A.bruts?.get(String(v.id)) ?? this.A.visages[k]; return b ? texture(...carre(b)) : null })
    // un objet par point du jury : à quel pays, le combien
    const q = [], j = []
    D.pays.forEach((p, k) => { for (let u = 0; u < p.jury; u++) { q.push(k); j.push(u) } })
    this.uJ = { q, j, n: q.length }; this.rJ = []; D.ordreJury.forEach((p, r) => { this.rJ[p] = r })
    this.mT = max(1, ...D.pays.map((p) => p.total))
    this.cj = D.pays.map((p) => this.teintes(p.code).map(rvb))
  }
  teintes(code) { return this.A.teintes[code] ?? ['#ffffff', '#ffcf6b'] }
  heure3(i, u) { return (i + u) * 1.2 }
  noms() { const n = this.D.gens.map((g) => g.prenom); return n.length < 2 ? n[0] || '' : n.slice(0, -1).join(', ') + ' et ' + n.at(-1) }
  roles() { const g = this.D.gens; return g.length !== 1 ? '' : g[0].jury ? 'Au jury' : 'Dans le public' }
  elu() { return this.D.hote >= 0 ? this.D.hote : this.D.classement[0] }

  // ═════ Les formes, gardées en mémoire
  get repos() { return this.W.repos }
  ancre(m) { return this.W.ancres?.[m] || this.W.ancre || [0, 6.2, 0] }
  F(cle, f) { let v = this.formes.get(cle); if (!v) { if (this.formes.size > 90) this.formes.clear(); v = f(); this.formes.set(cle, v) } return v }
  /** Rien ne passe devant un visage : la matière recule derrière le plan des photos. */
  derriere(f, z0) { return (i, t, o) => { f(i, t, o); if (o.z > z0) o.z = -5 - (o.z - z0) * 0.4 } }
  /** Mur fixe : aucun objet ne se déplace, chacun prend la couleur de l'image à sa place. */
  murFixe(cle, zones) {
    return this.F('mf' + cle, () => (i, t, o) => {
      this.repos(i, t, o)
      for (const r of zones) {
        const e = r.suit ? this.E.pg || [0, 0, 0] : [0, 0], u = (o.x - r.x - e[0]) / r.w, v = (o.y - r.y - e[1]) / r.h
        if (u <= -1 || u >= 1 || v <= -1 || v >= 1) continue
        const c = r.f(u, v); if (!c) continue
        const k = pow(max(0, sin(u * 2.4 + v - t * 1.3)), 22)
        o.r = c[0]; o.g = c[1]; o.b = c[2]; o.ry = k * 0.7; o.z += k * 0.3
      }
    })
  }
  pixDrap(code) { const p = pix[code] ?? pix.fr; return (u, v) => { const k = (min(44, floor((0.5 - v / 2) * 45)) * 60 + min(59, floor((u / 2 + 0.5) * 60))) * 3; return [max(p[k], 0.012), max(p[k + 1], 0.012), max(p[k + 2], 0.014)] } }
  drap(code, m, n = 0, o = {}) {
    const Q = this.W, A = this.ancre(m)
    if (Q.fixe) return this.murFixe(`d${code}${m}${o.w ?? ''}`, [{ x: A[0], y: A[1], w: o.w || 7.8, h: o.h ? 5.4 : 5, f: this.pixDrap(code) }])
    const d = Q.draps[n % Q.draps.length]
    return this.F(`d${code}${m}${n % Q.draps.length}${JSON.stringify(o)}`, () => imageForme(code, this.P.N, d[0], o.w || d[1] || 7, o.h || d[2] || 4.6, this.repos, { A, part: d[3] || 0.9, e: Q.serre || 1, ...o }))
  }
  /** La moitié de la largeur que la caméra voit au plus près, dans ce moment : un mot tient toujours dans l'écran. */
  large(m) { const c = this.W.cam[m], L = Array.isArray(c[0]) ? c : [c]; return min(...L.map((k) => (k[2] - abs(k[5] || 0) / 2 - 1) * Math.tan(((k[6] || 40) * PI) / 360) * (16 / 9) * cl(Math.cos(k[0]), 0.6, 1))) * 0.86 }
  txt(s, m, h, o = {}) {
    const Q = this.W, A = this.ancre(m); o = { lmax: this.large(m), ...o }
    if (Q.fixe) {
      const c = document.createElement('canvas'); c.width = 240; c.height = 120
      const x = c.getContext('2d', { willReadFrequently: true }); x.font = `700 ${s.length > 4 ? 84 : 132}px "Barlow Condensed"`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(s, 120, 66, 230)
      const d = x.getImageData(0, 0, 240, 120).data, a = rvb('#ffcf4a'), b = rvb('#0b2358')
      return this.murFixe('t' + s + m, [{ x: A[0], y: A[1], w: 10, h: 5, f: (u, v) => (d[(floor((0.5 - v / 2) * 119) * 240 + floor((u / 2 + 0.5) * 239)) * 4 + 3] > 110 ? a : b) }])
    }
    return this.F(`t${s}${m}${h}${JSON.stringify(o)}`, () => texteForme(s, Q, this.P.N, Q.chiffre || S.plat(), h, this.repos, Q.or || [Q.pal[2], Q.pal[3]], { A, s: Q.serreT || 1.05, ...o }))
  }
  /** Le décor s'assombrit derrière les lettres ; `h` : leur hauteur. */
  voiler(h, k = 1, l = 99, r = 1.3) { const E = this.E; E.voileR = r; E.voile = (this.W.voile ?? 0.35) * k; E.voileH = h; E.voileL = min(this.large(E.m), l) }
  places(n) { return Array.from({ length: n }, (_, j) => { if (this.W.six) return this.W.six(j, n); const l = n > 4 ? 3 : n > 1 ? min(3, n) : 1, r = floor(j / l), c = j % l, m = min(l, n - r * l); return [(c - (m - 1) / 2) * 6.6, (n > l ? 2.3 : 0.4) - r * 5.1, 2.5, 0] }) }
  /** Plusieurs pays ensemble : les Big 5 et le pays hôte. */
  ensemble(ids, m) {
    const Q = this.W, A = this.ancre(m), g = this.places(ids.length), codes = ids.map((i) => this.D.pays[i].code), cle = 'en' + codes
    if (Q.fixe) return this.murFixe(cle, codes.map((c, j) => ({ x: A[0] + g[j][0], y: A[1] + g[j][1], w: g[j][2], h: g[j][2] * 0.7, f: this.pixDrap(c) })))
    const N = this.P.N, n = codes.length
    return this.F(cle, () => codes.reduceRight((r, c, j) => imageForme(c, N, Q.drapPod || S.vague({ a: 0.3 }), g[j][2], g[j][2] * 0.68, r, { de: floor((N * j * 0.94) / n), part: 0.93 / n, A, x: g[j][0], y: g[j][1], z: g[j][3] || 0, e: Q.serre || 1 }), this.repos))
  }
  /** Un pays reçoit le public : son drapeau, et son tas exact de points à ses pieds. */
  tasForme(p, m, k, d) {
    const Q = this.W, A = this.ancre(m), f = this.drap(p.code, m, k), z = Q.pos12 || [0, -4.6, 3.4], u = Q.unite || 0.34, l = cl((d - 1.2) / 0.7), c = this.cj[p.i ?? this.D.pays.indexOf(p)], dec = this.P.N - p.total
    const rangs = max(5, Math.ceil(p.total / 26)), pas_ = rangs > 5 ? 0.34 * (5 / rangs) ** 0.5 : 0.34, tas = Q.tasP || TAS.rangee(pas_, rangs), demi = Q.tasP ? 0 : Math.ceil(p.total / rangs) * pas_ * 0.5
    return (i, t, o) => {
      if (i < dec) return f(i, t, o)
      const j = i - dec, v = cl((l * 1.6 - j / p.total) * 3)
      if (v <= 0) { o.s = 0; o.x = A[0]; o.y = A[1] + 8; o.z = A[2]; return }
      o.x = A[0] + z[0] - demi; o.y = A[1] + z[1] + (1 - v) * 7; o.z = A[2] + z[2]
      tas(j, o); o.s = u * (pas_ / 0.34)
      const q = j < p.jury ? c[0] : c[1]
      o.r = q[0]; o.g = q[1]; o.b = q[2]
    }
  }
  /** Le dernier pays pendant la remontée : son drapeau suit son chemin (E.pg). */
  grimpeur() {
    const Q = this.W, code = this.D.pays[this.D.dernier].code, E = this.E
    if (Q.fixe) return this.murFixe('gr', [{ x: 0, y: 0, w: 2.3, h: 1.6, suit: 1, f: this.pixDrap(code) }])
    const w = Q.mg || 2.1, f = this.F('gr', () => imageForme(code, this.P.N, Q.drapPod || S.vague({ a: 0.25 }), w, w * 0.67, this.repos, { part: 0.42, e: Q.serre || 1 })), L = floor(this.P.N * 0.42) * 0.985
    return (i, t, o) => { f(i, t, o); if (i < L) { const c = E.pg || [0, 0, 0]; o.x += c[0]; o.y += c[1]; o.z += c[2] } }
  }

  // ═════ Petits gestes
  ecrire(f) { this.ecrits.push(f) }
  T(...a) { this.ecrire(() => this.tx.T(...a)) }
  teinte(code, f = 0.75) { const c = this.teintes(code), E = this.E; E.kC.set(c[0]); E.k2.set(c[1]); E.kP = f; E.code = code }
  etapes(t, L) { const E = this.E; let k = 0; while (k + 1 < L.length && t >= L[k + 1][0]) k++; E.forme = L[k][1]; E.t0 = L[k][0]; E.dur = L[k][2] ?? 1.1; E.avant = k ? L[k - 1][1] : this.repos; return k }
  plan(k) { const c = this.W.cam[this.E.m]; this.E.cam = Array.isArray(c[0]) ? c[((k % c.length) + c.length) % c.length] : c }
  cadre(k, x, y, z, s, a = 1, o = {}) { const l = { tex: this.tp[k], x, y, z, s, a: this.tp[k] ? a : 0, ...o }; this.E.cadres.push(l); return l }
  entree(l, p) {
    const e = sortie(p), d = (this.W.entree || ((q) => ({ y: (1 - q) * 9 })))(e, l)
    l.x += d.x || 0; l.y += d.y || 0; l.z += d.z || 0; l.rz = (l.rz || 0) + (d.rz || 0); l.ry = (l.ry || 0) + (d.ry || 0); l.a *= d.a ?? cl(p * 4); if (d.s) l.s *= d.s
    return l
  }
  sous(l, d = 1.35) { return this.P.projeter(l.x, l.y - l.s * d * (this.W.cadre.ly || 1), l.z) }
  nomSous(l, k, px, p) { this.ecrire(() => { const o = this.sous(l); this.tx.T(this.D.gens[k].prenom, o.x, o.y, px, { f: 2, p, an: 'flou', max: 520 }) }) }
  get doux() { return this.W.typo.c3 || '#e9e4da' }
  /** Un pays et sa chanson, à la place que laisse la caméra. */
  bloc(p, mise, t, t1, mesure = '') {
    const M = MISES[mise], a = cl(t / 0.3), q = cl((t - t1 + 0.14) / 0.14), al = M.al, L = al === 'c' ? 1500 : 760, col = al !== 'c' && M.y === 500, y = M.y
    this.ecrire(() => {
      const X = this.tx, l = X.T(p.nom, M.x, y - (col ? 70 : 0), col ? 128 : 116, { al, p: a, q, max: L })
      if (col) X.puce(p.code, al === 'g' ? M.x + 42 : M.x - 42, y - 190, 62, a * (1 - q))
      else X.puce(p.code, al === 'c' ? 960 - l / 2 - 70 : al === 'g' ? M.x + l + 70 : M.x - l - 70, y, 62, a * (1 - q))
      X.T(p.artiste, M.x, y + (col ? 38 : 82), 58, { al, f: 2, p: (t - 0.12) / 0.3, q, max: L, an: 'flou' })
      if (p.titre) X.T(`« ${p.titre} »`, M.x, y + (col ? 104 : 140), 46, { al, f: 2, c: this.doux, p: (t - 0.2) / 0.3, q, max: L, an: 'flou' })
      if (mesure) X.T(mesure, M.x, y + (col ? 168 : 190), 34, { al, f: 2, c: this.doux, p: (t - 0.28) / 0.3, q, max: L, an: 'flou' })
    })
  }

  // ═════ Une image
  rendu(n, t, h = t + n * 20) {
    const Q = this.W, E = this.E, m = n === 9 && t < 0 ? LEVEE : PLAN[n], d = DUREE[n], tt = n === 12 || n === 2 || n === 3 ? t : max(0, t)
    this.ecrits = []
    Object.assign(E, { m, t: tt, q: cl(tt / d), ancre: this.ancre(m), vue: [0, 0], eclat: -1, noir: 0, kP: 0, e: ENERGIE[n], lueur: 1, cadres: [], roulis: 0, voile: 0, fige: null, etal: null, ev: 0, evq: 0, sepia: 0, code: null, prog: 0, podium: 0, pos: null, forme: this.repos, avant: this.repos, t0: -9, dur: 1 })
    this.plan(0)
    this['m' + n](t, h)
    if (Q.fixe) E.voile = 0
    if (Q.regler) Q.regler(E, tt, m, this)
    this.P.rendre(E, n === 12 ? h : t)
    this.x.clearRect(0, 0, W, H)
    this.ombres(n, t)
  }
  /** Des coins plus sombres là où il y a du texte. */
  ombres(n, t) {
    if (this.E.noir > 0.6) return
    const x = this.x, f = (x0, x1, y0, y1, a) => { if (a <= 0) return; const g = x.createLinearGradient(x0, y0, x1, y1); g.addColorStop(0, `rgba(0,0,0,${a})`); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H) }
    const cote = (a) => { if (this.E.vue[0] > 0.1) f(0, 980, 0, 0, a); else if (this.E.vue[0] < -0.1) f(1920, 940, 0, 0, a); else if (this.E.vue[1] > 0.05) f(0, 0, 0, 300, a); else f(0, 0, 1080, 700, a + 0.1) }
    if (n === 0) f(0, 1000, 0, 0, 0.78 * pas(t, 3.4, 4.2) * (1 - pas(t, 10, 10.5)))
    if (n === 2 || n === 3 || n === 7) cote(n === 3 ? 0.66 : 0.74)
    if (n === 6) { f(0, 0, 0, 230, 0.6); const a = 0.8 * pas(t, 8.6, 9.2); if (this.W.top5?.[2] === 'g') f(0, 900, 0, 0, a); else f(1920, 1020, 0, 0, a) }
    if (n === 9) f(0, 900, 0, 0, 0.72)
    if (n === 10) f(0, 0, 1080, 640, 0.75)
    // un décor clair s'assombrit sous les titres et les écrans habituels
    if (n === 12 && this.W.sombre) { x.fillStyle = `rgba(4,8,20,${this.W.sombre})`; x.fillRect(0, 0, W, H) }
  }
  textes() { for (const f of this.ecrits) f() }

  // ═════ 1. Un invité arrive
  m0(t) {
    const E = this.E, A = E.ancre, g = this.D.gens, n = min(3, g.length), v = pas(t, 3.2, 4.4) * (1 - pas(t, 10.2, 11.4)), q = pas(t, 10, 10.5)
    E.e = t < 3 ? 0.2 + t * 0.12 : 0.8; if (t >= 3 && t < 5) E.eclat = t - 3
    this.etapes(t, [[0, this.W.attente || this.repos, 1.2], [3, this.derriere(this.W.autour(this), A[2] + 1.2), 1.3]])
    E.vue = [0.2 * v, 0]; E.prog = cl(t / 3); E.ev = t < 3 ? 0 : t < 7 ? 1 : 2; E.evq = t < 3 ? t : t < 7 ? t - 3 : t - 7
    const s = [3, 2.1, 1.75][max(0, n - 1)]
    if (t > 3.1) for (let k = 0; k < n; k++) this.entree(this.cadre(k, A[0] + (k - (n - 1) / 2) * s * 2.15, A[1] + 0.2 + (n === 3 && k === 1 ? 1.6 : n === 3 ? -1 : 0), A[2] + 2, s), (t - 3.2 - k * 0.3) / 1.3)
    this.T('Bienvenue,', 110, 300, 92, { al: 'g', p: (t - 4) / 0.6, q, max: 760 }); this.T(this.noms() + ' !', 106, 436, 160, { al: 'g', p: (t - 4.5) / 0.6, q, max: 800 })
    this.T(this.roles(), 112, 560, 56, { al: 'g', f: 2, p: (t - 5.3) / 0.6, q, c: g[0]?.jury ? '#ffcf6b' : '#fff' })
    if (t < 10.4 && t > 0.7) this.ecrire(() => { this.x.save(); this.x.globalAlpha = 1 - q; this.tx.qr(236, 790, 230); this.x.restore() })
  }

  // ═════ 2. Ce soir : le mot de la soirée, dans la matière du monde
  m1(t) {
    const E = this.E, k = this.etapes(t, [[0, this.repos, 0.5], [3.1, this.txt(this.D.mot || 'CE SOIR', 2, 3.6), 1.7]])
    this.plan(k ? 3 : 0); this.voiler(2.6, pas(t, 3.3, 4.6)); E.ev = k; E.evq = t - E.t0; E.e = k ? 0.85 : 0.4; E.prog = cl(t / 10); E.vue = [0, -0.06 * pas(t, 3.6, 5)]
    if (t > 5.2 && t < 7.4) E.eclat = t - 5.2
    const [a, b] = this.D.titre.length > 1 ? this.D.titre : ['', this.D.titre[0]]
    this.T('Ce soir', 960, 540, 230, { p: (t - 0.6) / 0.7, q: pas(t, 2.7, 3.1) })
    this.T(a, 960, 868, 60, { f: 2, p: (t - 4) / 0.5, max: 1700 }); this.T(b, 960, 968, 108, { p: (t - 4.2) / 0.6, max: 1700 })
  }

  // ═════ 3. Le défilé
  m2(t) {
    const E = this.E, D = this.D, L = D.defile || [], k = min(max(0, L.length - 1), max(0, floor(t / MES))), u = t - k * MES, ids = L[k] || []
    if (!ids.length) return
    const forme = (j) => (L[j].length > 1 ? this.ensemble(L[j], 3) : this.drap(D.pays[L[j][0]].code, 3, j))
    E.forme = forme(k); E.avant = k ? forme(k - 1) : this.repos; E.t0 = k * MES; E.dur = 1; E.etal = 0.4
    this.plan(k); E.q = cl(u / MES); E.ev = k; E.evq = u; E.prog = k / max(1, L.length)
    if (ids.length > 1) {
      this.plan(0); E.vue = [0, -0.08]
      const g = this.places(ids.length), A = E.ancre
      this.ecrire(() => { const O = ids.map((_, j) => ({ ...this.P.projeter(A[0] + g[j][0], A[1] + g[j][1] - g[j][2] * 0.75 - 0.5, A[2] + (g[j][3] || 0)) })), lg = min(700, ...O.slice(1).map((o, j) => abs(o.x - O[j].x))) + 20; ids.forEach((i, j) => { const p = D.pays[i], o = O[j]; this.tx.T(p.nom, o.x, o.y, 64, { p: (u - 0.24 - j * 0.06) / 0.3, max: lg - 60 }); this.tx.T(p.artiste, o.x, o.y + 58, 40, { f: 2, p: (u - 0.36 - j * 0.06) / 0.3, c: this.doux, max: lg - 60 }) }) })
      return
    }
    const p = D.pays[ids[0]], mise = this.W.mises[k % this.W.mises.length]
    this.teinte(p.code); E.vue = MISES[mise].vue; this.bloc(p, mise, u - 0.04, k < L.length - 1 ? MES : 99, `${k + 1} sur ${L.length}`)
  }

  // ═════ 4. Les invités
  m3(t) {
    const E = this.E, A = E.ancre, g = this.D.gens
    E.forme = E.avant = this.derriere(this.W.autour(this), A[2] + 1.2); this.plan(1); E.q = 0.5 + 0.5 * sin(t * 0.3)
    if (!g.length) return
    const k = min(g.length - 1, max(0, floor(t / 1.2))), u = t / 1.2 - k, c = k % 2 ? -1 : 1, M = MISES[c > 0 ? 'gauche' : 'droite']
    // le portrait d'un côté, en entier ; ses photos et son nom de l'autre (cotePhotos)
    E.ev = k; E.evq = u; E.vue = [Math.sign(M.vue[0]) * 0.235, 0]; E.e = 0.55 + 0.25 * Math.exp(-max(0, u) * 2)
    const sort = k < g.length - 1 ? pas(u, 0.93, 1) : 0, l = this.entree(this.cadre(k, A[0], A[1] + 0.2, A[2] + 2, 2.7, 1 - sort), u / 0.3)
    l.y += 0.04 * sin(t * 2)
    this.T(g[k].prenom, M.x, 500, 160, { al: M.al, p: (u - 0.06) / 0.25, q: sort, max: 760 })
  }

  /** L'invité `i` a son portrait d'un côté ; de l'autre, son prénom, son rôle et ses `n` photos. */
  cotePhotos(i, n) {
    const g = i % 2 === 0, x = g ? 90 : 1830, al = g ? 'g' : 'd', y = n ? 120 : 470
    return { zone: { x: g ? 50 : 1030, y: 262, l: 840, h: 788 }, nom: [x, y, al, 150, 700], role: [x + (g ? 6 : -6), y + 108, al, 58] }
  }

  // ═════ 5. Le 12
  m4(t) {
    const E = this.E
    E.forme = this.txt('12', 5, 5.2, { part: 0.94 }); E.avant = this.W.attente || this.repos; E.t0 = 1.75; E.dur = 2
    E.noir = t < 1.9 ? 1 - 0.06 * pas(t, 0.9, 1.9) : t < 3.8 ? mix(0.72, 0.5, (t - 1.9) / 1.9) : 0.5 * (1 - pas(t, 3.8, 4.05))
    E.e = t < 3.8 ? 0.35 : 1; E.lueur = t < 3.8 ? 0.5 : mix(2.6, 1.5, cl((t - 3.8) / 1.6)); E.ev = t < 1.9 ? 0 : t < 3.8 ? 1 : 2; E.evq = t < 1.9 ? t : t < 3.8 ? t - 1.9 : t - 3.8; E.prog = cl(t / 6.3)
    this.voiler(5.2, pas(t, 3.6, 4.1), 7.5)
    this.T('points, la soirée', 960, 956, 92, { p: (t - 4.2) / 0.6 })
  }

  // ═════ 6. Fin des votes
  m5(t) {
    const E = this.E, x = this.x
    const k = this.etapes(t, [[0, this.repos, 0.3], [2.4, this.W.scene || this.repos, 0.7], [3.4, this.txt('STOP', 7, 3.7), 0.55], [4.1, this.txt('VOTING', 7, 3), 0.55], [4.8, this.txt('NOW!', 7, 3.7), 0.6], [7.4, this.repos, 1.5]])
    this.plan(k >= 2 ? 1 : 0); this.voiler(3, pas(t, 3.2, 3.8) * (1 - pas(t, 7.4, 8))); E.etal = 0.25; E.ev = k; E.evq = t - E.t0; E.prog = cl(t / 10)
    if (t >= 3.4 && t < 4.8) E.fige = 3.4 + (t - 3.4) * 0.06
    if (t > 5.3 && t < 7.4) E.eclat = t - 5.3
    E.e = t < 3.4 ? 0.5 : t < 4.8 ? 0.35 : 0.95; E.kC.set('#ff2a1f'); E.k2.set('#ff5a1f'); E.kP = t > 3.4 ? 0.8 * (1 - pas(t, 7.4, 8.4)) : 0
    if (t > 0.3 && t < 2.4) {
      this.T('Europe,', 600, 540, 190, { p: (t - 0.3) / 0.35, max: 720 })
      if (t > 1.4) this.ecrire(() => { const u = sortie((t - 1.4) / 0.3); x.save(); x.strokeStyle = '#ff3b2f'; x.lineWidth = 20; x.lineCap = 'round'; x.beginPath(); x.moveTo(270, 575); x.lineTo(270 + 660 * u, 575 - 60 * u); x.stroke(); x.restore() })
      this.T('euh…', 1360, 540, 170, { p: (t - 1.9) / 0.25 })
    } else if (t >= 2.6 && t < 3.4) this.T('LE SALON,', 960, 540, 230, { p: (t - 2.6) / 0.3, an: 'zoom', max: 1700 })
    this.T('Les votes sont clos', 960, 560, 150, { p: (t - 7.7) / 0.6, max: 1700 })
  }

  // ═════ 7. Le jury : un objet, un point ; chaque pays a sa place dans le décor
  m6(t) {
    const Q = this.W, D = this.D, P = this.P, U = this.uJ, R = this.rJ, n = D.pays.length, E = this.E, mont = sortie(cl((t - 0.8) / 5.2)), tri = pas(t, 6.2, 8.2), top = pas(t, 8.6, 9.4)
    if (!n) return
    this.plan(t < 8.6 ? 0 : 1); E.q = t < 8.6 ? t / 8.6 : (t - 8.6) / 4.4; E.prog = cl(t / 13); E.ev = t < 6.2 ? 0 : t < 8.6 ? 1 : 2; E.evq = t < 6.2 ? t : t < 8.6 ? t - 6.2 : t - 8.6
    const pl = D.pays.map((_, i) => { const a = Q.place(i, n, this), b = Q.place(R[i], n, this); return [mix(a[0], b[0], tri), mix(a[1], b[1], tri), mix(a[2], b[2], tri)] })
    const u = (Q.unite || 0.34) * (Q.serreU || 1), a0 = Q.arrive || [0, 6, 0]
    E.forme = E.avant = (i, ti, o) => {
      if (i >= U.n) { this.repos(i, ti, o); if (Q.vide8) o.s = 0; return }
      const c = U.q[i], j = U.j[i], b = pl[c], v = cl((mont * D.pays[c].jury - j) * 0.8)
      if (v <= 0) { o.s = 0; o.y = -5; return }
      o.x = b[0]; o.y = b[1]; o.z = b[2]; Q.tas(j, o)
      if (v < 1) { o.x += a0[0] * (1 - v); o.y += a0[1] * (1 - v); o.z += a0[2] * (1 - v) }
      const k = this.cj[c][j % 5 === 4 ? 1 : 0], f = R[c] < 5 ? 1 : 1 - top * 0.55
      o.s = u; o.r = k[0] * f; o.g = k[1] * f; o.b = k[2] * f
    }
    if (Q.voile8) { this.voiler(8.5, (Q.voile8 / (Q.voile ?? 0.35)) * pas(t, 0, 0.8), 99, 2.2); E.voileL *= 1.25 }
    E.vue = [(Q.top5?.[2] === 'g' ? 1 : -1) * (Q.vj ?? 0.03) * top, 0.03]
    this.T('Les points du jury', Q.titreJ?.[0] ?? 960, Q.titreJ?.[1] ?? 84, 88, { al: Q.titreJ?.[2] || 'c', p: t / 0.7 })
    this.ecrire(() => {
      const X = this.tx, d = Q.etiq || [0, -0.55, 0], b0 = Q.petit8 ? 27 : 30, cote = Q.etiqC || 'sous'
      for (const i of D.pays.map((_, k) => k).sort((a, b) => R[b] - R[a])) {
        const p = D.pays[i], s = Math.round(mont * p.jury), b = pl[i], o = P.projeter(b[0] + d[0], b[1] + d[1], b[2] + d[2]), cinq = R[i] < 5, sous = !cinq && (Q.top5?.[2] === 'g' ? o.x < 700 : o.x > 1230) && o.y > 240 && o.y < 810, h = cinq ? mix(b0, Q.hTop || 44, top) : b0, a = cinq ? 1 : 1 - top * (sous ? 1 : 0.45), px = cinq ? mix(b0 + 4, Q.pTop || 56, top) : b0 + 4
        X.puce(p.code, o.x, o.y, h, a)
        if (cote === 'sous') X.T(String(s), o.x, o.y + h * 0.5 + px * 0.55, px, { f: 2, q: 1 - a })
        else { const g = cote === 'droite' ? 1 : -1; X.T(String(s), o.x + g * (h * 0.67 + 10), o.y, px, { f: 2, al: g > 0 ? 'g' : 'd', q: 1 - a }) }
      }
      const L = Q.top5 || [1830, 300, 'd'], sg = L[2] === 'g' ? 1 : -1
      D.ordreJury.slice(0, 5).forEach((i, r) => { const q = (t - 8.9 - (4 - r) * 0.22) / 0.4, y = L[1] + r * 112, p = D.pays[i]; if (q <= 0) return; X.puce(p.code, L[0] + sg * 46, y, 62, q); X.T(p.nom, L[0] + sg * 108, y - 4, 66, { al: L[2], p: q, max: 430 }); X.T(String(p.jury), L[0] + sg * 560, y, 74, { f: 2, al: L[2], p: q }) })
    })
  }

  // ═════ 8. Le public
  m7(t) {
    const D = this.D, L = D.appels, E = this.E, k = min(L.length - 1, max(0, floor(t / UN))), u = t - k * UN
    if (!L.length) return
    const p = D.pays[L[k]], av = k ? D.pays[L[k - 1]] : null, fort = cl(p.total / this.mT), mise = this.W.mises[k % this.W.mises.length], M = MISES[mise], col = M.y === 500, al = M.al, X = this.tx, A = E.ancre
    E.t0 = k * UN; E.dur = 1.05; E.etal = 0.4; E.vue = M.vue; this.plan(k); E.q = cl(u / UN); this.teinte(p.code); E.ev = k; E.evq = u; E.prog = k / L.length; E.force = fort
    E.forme = this.tasForme(p, 9, k, u); E.avant = av ? this.tasForme(av, 9, k - 1, UN) : this.repos
    if (u > 1.35 && p.douze.length && u < 3.5) E.eclat = u - 1.35
    E.e = u < 1.35 ? 0.5 : mix(0.55, 1, fort) - (u - 1.35) * 0.06
    const q = k < L.length - 1 ? (u - UN + 0.16) / 0.16 : 0
    this.ecrire(() => {
      const l = X.T(p.nom, M.x, M.y - (col ? 120 : 0), col ? 120 : 108, { al, p: u / 0.28, q, max: col ? 760 : 1000 }), e = cl(u / 0.2) * (1 - cl(q))
      if (col) X.puce(p.code, al === 'g' ? M.x + 42 : M.x - 42, M.y - 235, 60, e)
      else X.puce(p.code, al === 'c' ? 960 - l / 2 - 70 : al === 'g' ? M.x + l + 70 : M.x - l - 70, M.y, 58, e)
      if (u <= 1.35) return
      const n = Math.round(mix(p.jury, p.total, sortie((u - 1.35) / 0.5))), o = { al, p: (u - 1.35) / 0.25, q, an: 'zoom' }
      if (col) { X.T(String(n), M.x, M.y + 55, 230, o); X.T(n > 1 ? 'points' : 'point', M.x, M.y + 190, 54, { al, f: 2, q }) } else X.T(pluriel(n, 'point'), M.x, M.y + 112, 104, o)
    })
    // ceux qui lui ont donné leur 12 viennent devant
    if (u > 1.75) { const v = p.douze.slice(0, 5), n = v.length; v.forEach((g, j) => { const l = this.cadre(g, A[0] + (j - (n - 1) / 2) * (n > 3 ? 3.4 : 4.1), A[1] + (this.W.dy12 ?? 0.6), A[2] + 4.2, n > 3 ? 1.4 : 1.8, 1 - cl(q)); this.entree(l, (u - 1.75 - j * 0.12) / 0.6); this.nomSous(l, g, 42, cl((u - 2.2 - j * 0.12) / 0.3) * (1 - cl(q))) }) }
    const rg = new Map(L.map((i, j) => [i, j])), fait = (i) => { const r = rg.get(i); return r !== undefined && (r < k || (r === k && u > 1.85)) }, tete = D.pays.map((x, i) => [i, fait(i) ? x.total : x.jury]).sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, 5), y = mise.startsWith('haut') ? 1015 : 62
    this.ecrire(() => tete.forEach(([i, n], j) => { const x = 960 + (j - 2) * 250; X.puce(D.pays[i].code, x - 50, y, 42); X.T(String(n), x + 34, y + 2, 50, { f: 2 }) }))
  }

  // ═════ 9. Le compte à rebours
  m8(t) {
    const E = this.E, k = min(5, floor(max(0, t))), u = t - k, f = (j) => this.txt(j < 5 ? String(5 - j) : '0', 10, 4.9 + j * 0.12, { part: 0.92, ep: 1 })
    E.forme = f(k); E.avant = k ? f(k - 1) : this.repos; E.t0 = k; E.dur = 0.55; E.etal = 0.3; this.plan(k); E.q = cl(t / 6); E.ev = k; E.evq = u; E.prog = cl(t / 6)
    this.voiler(5, pas(t, 0, 0.5), 5)
    E.e = 0.45 + k * 0.09 + 0.25 * Math.exp(-u * 2.4); E.lueur = 1 + 0.8 * Math.exp(-u * 2.6); E.kP = k / 7; E.kC.set(this.W.alerte || '#ff3b1f'); E.k2.set(this.W.alerte || '#ff3b1f')
  }

  // ═════ 10. Le dernier pays : il entre (t < 0), puis il remonte
  m9(t) {
    const Q = this.W, D = this.D, E = this.E, X = this.tx, a = D.pays[D.dernier], dev = D.devant.slice(-9), saut = D.devant.length - dev.length, n = dev.length, monte = t >= 0
    if (!a) return
    const s = monte ? X.score(t) : a.jury, e = 7 + t
    let pk = 0
    if (monte) { for (let j = 0; j < 6; j++) pk += max(0, X.position(X.score(max(0, t - j * 0.06))) - saut) / 6 }
    const ch = (k) => Q.chemin(cl(k / (n + 0.6)), k, n), pos = ch(min(pk, n + 0.6)), nb = (v) => D.devant.filter((i) => D.pays[i].total < v).length, passe = nb(s), g = this.grimpeur()
    let tp = -9
    if (monte) for (let q = t; q > max(0, t - 2.2); q -= 0.05) if (nb(X.score(q)) < passe) { tp = q; break }
    E.pg = pos; this.teinte(a.code, 0.7); E.ev = passe; E.evq = tp > 0 ? t - tp : 9; E.prog = monte ? cl(t / 14.6) : 0
    if (!monte) {
      this.etapes(max(0, e), [[0, this.drap(a.code, LEVEE, 0), 1.2], [3.1, g, 1.3]]); E.t0 -= 7                       // l'heure du décor part de - 7
      this.plan(e < 3.1 ? 0 : 1); E.q = e < 3.1 ? cl(e / 3.1) : (e - 3.1) / 3.9; E.e = 0.6 + 0.3 * pas(e, 0.3, 0.8); if (e > 0.9 && e < 3) E.eclat = e - 0.9
    } else { E.forme = E.avant = g; E.e = 0.55 + 0.35 * E.prog + 0.3 * Math.exp(-E.evq * 2); E.lueur = 1 + 0.9 * Math.exp(-E.evq * 2.2) }
    const seul = !monte && e < 3.1, suit = Q.suivre ?? 0.8
    if (!seul) E.ancre = Q.base.map((b, i) => mix(b, pos[i], suit))
    E.pos = pos; E.pk = pk; E.vue = seul ? [-0.16, 0.03] : [Q.vf?.[0] ?? 0.14, Q.vf?.[1] ?? 0]
    if (!seul) {
      const L = dev.map((i, k) => { const c = ch(k + 1), q = Q.rival ? Q.rival(c, k) : [c[0], c[1], c[2] - 1.2], p = D.pays[i], bat = p.total < s, al = monte ? 1 : cl((e - 3.4 - k * 0.18) / 0.5), l = { tex: this.dr[p.code], x: q[0], y: q[1], z: q[2], s: (Q.rs || 0.95) * min(1, 7.5 / n), a: this.dr[p.code] ? al : 0, lum: bat ? 0.35 : 1 }; E.cadres.push(l); return [l, p, bat, al, k] })
      this.ecrire(() => { const pris = []; for (const [l, p, bat, al, k] of L) { const o = this.sous(l); if (abs(pk - k - 1) < 0.55 || (o.x < (monte ? 620 : 980) && !Q.libre) || o.y > 1050 || o.y < 20 || o.x > 1880 || pris.some(([a, b]) => abs(a - o.x) < 250 && abs(b - o.y) < 40)) continue; pris.push([o.x, o.y]); X.T(`${p.nom}  ${p.total}`, cl(o.x, 240, 1690), cl(o.y, 40, 1040), 38, { f: 2, p: al, c: bat ? '#9a9a9a' : '#fff', an: 'flou', max: 420 }) } })
    }
    if (!monte) { if (seul) { this.T(a.nom, 1400, 905, 130, { p: (e - 0.2) / 0.5, q: (e - 2.8) / 0.3, max: 900 }); this.T(`${pluriel(a.jury, 'point')} du jury, il reste le public`, 1400, 1006, 52, { f: 2, p: (e - 0.8) / 0.4, q: (e - 2.8) / 0.3, max: 900 }) } return }
    const gagne = D.gagne && s >= a.total, tete = max(0, ...D.pays.filter((p) => p !== a).map((p) => p.total)), pr = gagne ? undefined : D.devant.find((i) => D.pays[i].total >= s), reste = tete + 1 - s
    this.T(a.nom, 90, 130, 92, { al: 'g', max: 700 }); this.T(String(s), 90, 330, 290, { al: 'g', max: 700 }); this.T(s > 1 ? 'points' : 'point', 90, 500, 56, { al: 'g', f: 2 })
    if (pr !== undefined) { this.T('Prochain à dépasser', 90, 640, 44, { al: 'g', f: 2, c: this.doux }); this.ecrire(() => { X.puce(D.pays[pr].code, 130, 716, 56); X.T(`${D.pays[pr].nom}, ${D.pays[pr].total}`, 190, 716, 60, { al: 'g', f: 2, max: 560 }) }) } else this.T('Plus personne devant', 90, 716, 60, { al: 'g', f: 2 })
    this.T(reste > 0 && !gagne ? `encore ${reste} pour gagner` : 'en tête !', 90, 900, reste > 0 && !gagne ? 92 : 130, { al: 'g', max: 700 })
  }

  // ═════ 11. Le vainqueur (et, dans l'ouverture, le pays hôte)
  m10(t) {
    const Q = this.W, E = this.E, p = this.D.pays[this.elu()], hote = this.D.hote >= 0
    if (!p) return
    E.forme = Q.victoire ? this.F('vic' + p.code, () => Q.victoire(this, p.code)) : this.drap(p.code, 13, Q.dv ?? 0, Q.vicT || { w: 11, h: 7 }); E.avant = this.repos; E.t0 = 0; E.dur = 1.1; E.etal = 0.35
    this.teinte(p.code, 0.85); if (t > 0.55) E.eclat = t - 0.55
    E.e = 0.8 + 0.2 * pas(t, 0, 0.5); E.lueur = mix(2, 1.15, cl(t / 2)); E.prog = 1; E.ev = 1; E.evq = t; E.vue = [0, Q.vv ?? 0.05]
    this.ecrire(() => { const l = this.tx.T(p.nom, 960, 868, 170, { p: (t - 0.1) / 0.45, max: 1500 }); if (l) this.tx.puce(p.code, 960 - l / 2 - 100, 868, 84, cl(t / 0.3)) })
    this.T(hote ? 'le pays hôte' : `remporte la soirée avec ${pluriel(p.total, 'point')}`, 960, 990, 70, { f: 2, p: (t - 0.7) / 0.5, max: 1700 })
  }

  // ═════ 12. Le podium
  m11(t) {
    const Q = this.W, E = this.E, P = this.P, trois = this.D.classement.slice(0, 3).map((i) => this.D.pays[i]), place = Q.fixe ? Q.podium.map(([x, y, , l]) => [x, y, E.ancre[2], l]) : Q.podium, quand = [4.2, 2.3, 0.7], N = P.N * 0.29
    if (!trois.length) return
    const nomme = () => this.ecrire(() => trois.forEach((p, j) => { const o = P.projeter(place[j][0], place[j][1] - (place[j][3] || 2.3) * 0.66 - 0.75, place[j][2]), e = (t - quand[j] - 0.35) / 0.4; this.tx.T(p.nom, o.x, o.y, j ? 58 : 76, { p: e, max: j ? 430 : 560 }); this.tx.T(pluriel(Math.round(p.total * cl((t - quand[j] - 0.35) / 1)), 'point'), o.x, o.y + (j ? 58 : 72), j ? 48 : 58, { f: 2, p: e }) }))
    const base = Q.fixe ? null : this.F('pod', () => trois.reduceRight((r, p, j) => { const l = place[j][3] || 2.3; return imageForme(p.code, P.N, Q.drapPod || S.vague({ a: 0.3 }), l, l * 0.66, r, { de: floor(P.N * j * 0.29), part: 0.28, x: place[j][0], y: place[j][1], z: place[j][2], e: Q.serre || 1 }) }, this.repos)), tmp = {}
    E.avant = this.repos
    if (Q.fixe) { const n = quand.filter((q, j) => t > q && j < trois.length).length, z = trois.map((p, j) => ({ x: place[j][0], y: place[j][1], w: place[j][3] || 2.3, h: (place[j][3] || 2.3) * 0.66, f: this.pixDrap(p.code) })); E.forme = this.murFixe('pod' + n, z.slice(trois.length - n)); E.avant = n ? this.murFixe('pod' + (n - 1), z.slice(trois.length - n + 1)) : this.repos; E.t0 = n ? quand[trois.length - n] : -9 } else E.forme = (i, ti, o) => {
      const j = floor(i / N)
      if (j >= trois.length) return base(i, ti, o)
      const p = (cl((t - quand[j] + 0.1) / 0.9) - R1[i] * 0.3) / 0.7
      if (p <= 0) return this.repos(i, ti, o)
      if (p >= 1) return base(i, ti, o)
      this.repos(i, ti, o); Object.assign(tmp, { x: 0, y: 0, z: 0, rx: 0, ry: 0, rz: 0, s: 1, r: 1, g: 1, b: 1 }); base(i, ti, tmp); Q.vol(cl(p), i, o, tmp, ti)
    }
    E.q = 0.5 + 0.5 * sin(t * 0.16 - PI / 2); E.podium = 1; E.prog = cl(t / 4.8); E.ev = t < 4.2 ? 0 : 1; E.evq = t < 4.2 ? t : t - 4.2
    if (t > 4) this.teinte(trois[0].code, 0.6 * pas(t, 4, 4.6))
    if (t > 5) { const z = (t - 5) % 4.6; if (z < 2.2) E.eclat = z }
    E.e = 0.7 + 0.2 * pas(t, 3.9, 4.6); E.vue = [0, 0.04]
    nomme()
  }

  // ═════ 13. Le décor seul, sous les écrans habituels et les titres
  m12(t) { this.E.q = 0.5 + 0.5 * sin(t * 0.09); this.E.e = 0.5 + 0.06 * sin(t * 0.7); this.E.ev = 0; this.E.prog = 0.5 }

  // ═════ D'un moment à l'autre : des lames s'effacent l'une après l'autre
  garder() { const a = this.avant.getContext('2d'); a.drawImage(this.g, 0, 0, 960, 540); a.drawImage(this.x.canvas, 0, 0, 960, 540) }
  passage(u) {
    const x = this.x, n = 16, l = W / n
    for (let i = 0; i < n; i++) {
      const p = cl((u / 0.7) * 1.6 - (i / n) * 0.6), w = l * (1 - sortie(p))
      if (w < 0.5) continue
      x.drawImage(this.avant, i * 60, 0, 60, 540, i * l, 0, w + 0.6, H)
      if (p > 0) { x.fillStyle = this.W.pal[2]; x.globalAlpha = 0.8 * (1 - p); x.fillRect(i * l + w, 0, 7, H); x.globalAlpha = 1 }
    }
  }
}
/** La classe `Spectacle` qu'attend index.js, pour un monde. */
export const spectacle = (monde) => class Spectacle extends Regie { constructor(g, d, A, o) { super(g, d, A, o, monde) } }
