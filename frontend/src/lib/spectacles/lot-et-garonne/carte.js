// La carte : la Garonne de sa source à l'océan, et seize rivières qui la rejoignent ; un invité par rivière. Les points et la remontée
// du dernier pays s'y lisent en descendant vers l'océan.
import { GEO } from './fleuves.js'
import { INVITES } from './couleurs.js'
import { x, D, PAYS, W, H, PI, TAU, sin, cos, abs, min, max, floor, hypot, round, pow, cl, mix, lin, pas, io, so, bond, NUIT, NOIR, CREME, JAUNE, LOT, IM, chemin, decale, au, courant, T, R, rond, boite, drapeau, voile, visage, couvrir, fete, GENS } from './outils.js'

// simplifiées d'après les villes qu'elles traversent ; confluences : Neste à Montréjeau, Salat à Boussens, Arize à Carbonne, Save à Grenade,
// Gimone près de Castelsarrasin, Arrats près de Valence, Séoune près d'Agen, Gers à Layrac, Baïse et Lot à Aiguillon, Avance à Marmande, Dropt à Caudrot, Ciron à Barsac
const FLEUVES = { ...GEO, Tarn: GEO.Tarn.slice(10),
  Save: [[.84, 43.38], [.91, 43.47], [1.08, 43.61], [1.29, 43.77]], Gers: [[.587, 43.646], [.664, 43.85], [.62, 43.93], [.65, 44.06], [.65, 44.15]],
  'Baïse': [[.405, 43.515], [.37, 43.96], [.34, 44.135], [.30, 44.18], [.29, 44.28]], Dropt: [[.89, 44.68], [.62, 44.64], [.40, 44.67], [.18, 44.67], [.08, 44.65], [-.15, 44.58]],
  Salat: [[1.17, 42.80], [1.14, 42.98], [1.02, 43.10], [.97, 43.18]], Arize: [[1.40, 42.98], [1.35, 43.10], [1.27, 43.22], [1.226, 43.29]], Neste: [[.42, 43.0], [.50, 43.07], [.566, 43.09]],
  Gimone: [[.87, 43.63], [.99, 43.88], [1.09, 44.0]], Arrats: [[.88, 43.73], [.77, 43.90], [.86, 44.08]], 'Séoune': [[1.16, 44.32], [.98, 44.27], [.82, 44.21], [.70, 44.17]],
  Avance: [[.12, 44.06], [.16, 44.28], [.10, 44.47]], Ciron: [[-.10, 44.12], [-.22, 44.35], [-.32, 44.58]],
  Garonne: [...GEO.Garonne, [-.60, 45.05], [-.70, 45.25], [-.90, 45.45], [-1.10, 45.58], [-1.45, 45.72], [-2.1, 45.9], [-3.4, 46.2], [-6.5, 46.8]],          // l'estuaire, puis l'océan
  'Ariège': [[1.62, 42.80], ...GEO['Ariège'].filter((p) => p[1] > 42.9)] }
const EM = 350, mo = ([a, b]) => [(a + 1.75) * EM * .72, (45.75 - b) * EM];
/** Une ligne régulière puis adoucie : la géographie garde ses méandres, le trait devient un ruban. */
function regulier(p, pas_ = 6) { const c = chemin(p), n = max(2, round(c.L / pas_)), o = []; for (let i = 0; i <= n; i++) { const a = au(c, c.L * i / n); o.push([a.x, a.y]); } return o; }
function doux(p, s) { const n = p.length, k = Math.ceil(s * 2.5), g = Array.from({ length: 2 * k + 1 }, (_, j) => Math.exp(-((j - k) ** 2) / (2 * s * s))); return p.map((_, i) => { let X = 0, Y = 0, S = 0; const m = min(k, i, n - 1 - i); for (let j = -m; j <= m; j++) { const q = p[i + j], w = g[j + k]; X += q[0] * w; Y += q[1] * w; S += w; } return [X / S, Y / S]; }); }
const LF = 12.5
export const TRONC = chemin(doux(regulier(FLEUVES.Garonne.map(mo)), 6))
const pres = (c, [X, Y]) => { let b = 0, d = 1e9; c.p.forEach((q, i) => { const e = hypot(q[0] - X, q[1] - Y); if (e < d) { d = e; b = i; } }); return b; };
/** Un affluent qui rejoint le fleuve `c` et coule ensuite à côté, décalé de `d`. */
function rejoint(c, nom, d, debut = null) { const p = regulier([...(debut ? [debut] : []), ...FLEUVES[nom].map(mo)]), q = decale(c, d), j = pres(c, p[p.length - 1]), haut = doux(p, 4), coupe = max(3, haut.length - 7 - round(abs(d) / 6)), tout = [...haut.slice(0, coupe), ...regulier([haut[coupe - 1], q[min(q.length - 1, j + 9)]]).slice(1, -1), ...q.slice(j + 9)], s = doux(tout, 4), r = tout.map((v, i) => { const w = pas(abs(i - coupe), 14, 34); return [mix(s[i][0], v[0], w), mix(s[i][1], v[1], w)]; }); const u = chemin(r); return Object.assign(u, { j, seul: u.l[min(coupe, u.l.length - 1)] }); }
// d'où vient chaque rivière sur l'écran : les sources du Gers et de ses voisines se touchent, on les écarte
const SOURCES = { 8: { Save: [548, 884], Gers: [470, 985], 'Baïse': [395, 890] }, 16: { Save: [570, 872], Neste: [500, 1010], Gimone: [492, 905], Arrats: [398, 905], Gers: [318, 850], 'Baïse': [262, 768] } }
const DROITE = ['Salat', 'Arize', 'Ariège', 'Tarn', 'Séoune', 'Lot', 'Dropt', 'Dordogne'], GAUCHE = ['Neste', 'Save', 'Gimone', 'Arrats', 'Gers', 'Baïse', 'Avance', 'Ciron']          // de l'amont vers l'aval
const ORDRE = ['Lot', 'Tarn', 'Dordogne', 'Ariège', 'Gers', 'Baïse', 'Save', 'Dropt', 'Salat', 'Gimone', 'Neste', 'Ciron', 'Séoune', 'Arrats', 'Avance', 'Arize']           // l'invité k : la rivière k
const bassins = new Map()
/** Le bassin pour `n` invités : huit rivières, puis une de plus par invité, jusqu'à seize ; `l` : la largeur d'un courant. */
export function bassinDe(n) {
  const m = min(16, max(8, n)); if (bassins.has(m)) return bassins.get(m)
  const noms = ORDRE.slice(0, m), l = LF * min(1, 11 / (m + 1)), S = SOURCES[m > 8 ? 16 : 8], rive = (r, s) => r.filter((v) => noms.includes(v)).map((nom, i) => [nom, s * (i + 1)])
  const v = [...rive(DROITE, 1), ...rive(GAUCHE, -1)].map(([nom, r]) => ({ nom, k: ORDRE.indexOf(nom), col: INVITES[ORDRE.indexOf(nom)], c: rejoint(TRONC, nom, r * l, S[nom] ?? null) })).sort((a, b) => a.k - b.k)
  bassins.set(m, Object.assign(v, { largeur: l })); return v
}
const HUIT = () => bassinDe(8)
const DEP = GEO.dep.map(mo), VILLES = [['Toulouse', 1.44, 43.6, 1, 2.8], ['Agen', .62, 44.2, 1], ['Marmande', .165, 44.5, 1, 4.6], ['Bordeaux', -.58, 44.84, -1]].map(([nom, a, b, s, e]) => ({ nom, s, e: e ?? (s > 0 ? 4.6 : 4.4), i: pres(TRONC, mo([a, b])) }));
const dA = TRONC.l[VILLES[0].i], dBec = TRONC.l[pres(TRONC, mo([-.55, 44.97]))], dMer = TRONC.l[pres(TRONC, mo([-1.1, 45.58]))];
/** La caméra : le point du monde au centre de `X, Y` de l'écran, à l'échelle `z`. */
export const cam = (cx, cy, z, X = 960, Y = 540) => { x.translate(X, Y); x.scale(z, z); x.translate(-cx, -cy); };
export const VUE = () => { x.translate(597, 18); x.scale(.93, .93); };
function departement(a = 1) { if (a <= 0) return; x.save(); x.globalAlpha *= a; x.beginPath(); DEP.forEach((p, i) => i ? x.lineTo(...p) : x.moveTo(...p)); x.closePath(); x.fillStyle = '#22367F'; x.fill(); x.restore(); }
function ville(v, z, a = 1, px = 30) { if (a <= 0) return; const q = TRONC.p[v.i], g = au(TRONC, TRONC.l[v.i]).a + PI / 2, d = v.e * LF * v.s, X = q[0] + cos(g) * d, Y = q[1] + sin(g) * d; x.save(); x.globalAlpha *= a; x.translate(X, Y); x.scale(1 / z, 1 / z); rond(0, 0, 10, CREME); rond(0, 0, 5, NUIT); T(v.nom, v.s > 0 ? 20 : -20, 0, px, { al: v.s > 0 ? 'g' : 'd', g: 600, fond: null }); x.restore(); }
/** Tout le bassin `F`. `b(k)` : ce qui a coulé de la rivière k ; `g` : de la Garonne ; `pale(k)` : cette rivière n'a personne. */
export function bassin(t, b, g = 1, { reflet = .34, F = HUIT(), pale = null } = {}) { const l = F.largeur; courant(TRONC, [CREME], l + .8, { b: g, t, v: 150, reflet, bout: g < 1 }); F.forEach((r) => { const p = b(r.k); if (p <= 0) return; const v = pale?.(r.k); if (v) { x.save(); x.globalAlpha *= .28; } courant(r.c, [r.col], l + .8, { b: p, t, v: 150, reflet, bout: p < 1 }); if (v) x.restore(); }); }
const nomFleuve = (r, a) => { if (a <= 0) return; if (['Ariège', 'Save', 'Gers', 'Baïse'].includes(r.nom)) { const [X, Y] = r.c.p[0]; x.save(); x.globalAlpha *= a; T(r.nom, X, Y + 32, 30, { al: 'c', g: 600, c: r.col }); x.restore(); return; } const q = au(r.c, r.c.seul * ({ Dropt: .5, 'Baïse': .4, Gers: .3, Save: .55, 'Ariège': .45 }[r.nom] ?? .5)); let an = q.a; if (cos(an) < 0) an += PI; if (abs(sin(an)) > .8) an = r.nom === 'Ariège' ? PI / 2 : -PI / 2; x.save(); x.translate(q.x, q.y); x.rotate(an); x.globalAlpha *= a; T(r.nom, 0, -26, 32, { al: 'c', g: 600, c: r.col }); x.restore(); };
/** Un courant qui s'élargit : `l(i)` donne sa largeur au point i. */
function evase(p, C, l, i0, i1) { const c = { p, l: [] }, n = C.length, bord = C.map((_, j) => j).concat(n).map((j) => p.map((q, i) => { const a = p[max(0, i - 1)], b = p[min(p.length - 1, i + 1)], X = b[0] - a[0], Y = b[1] - a[1], h = hypot(X, Y) || 1, d = (j / n - .5) * l(i); return [q[0] - Y / h * d, q[1] + X / h * d]; })); C.forEach((k, j) => { x.fillStyle = k; x.beginPath(); for (let i = i0; i <= i1; i++) x.lineTo(...bord[j][i]); for (let i = i1; i >= i0; i--) x.lineTo(...bord[j + 1][i]); x.fill(); }); }
const SOUS_DOUZE = [514, 64]          // le tableau, plus bas : la place des photos de ceux qui ont mis 12 points
const FOND = () => R(0, 0, W, H, NUIT)
export const paysDe = (i) => PAYS[i] ?? { nom: '', code: '', c: [CREME, JAUNE, CREME], jury: 0, pub: 0, total: 0 }
/** La place de chacun pour ces points ; à égalité, l'ordre du classement final. */
export const rangs = (pts) => { const pl = new Map(D.classement.map((i, k) => [i, k])), r = []; PAYS.map((_, i) => i).sort((a, b) => pts[b] - pts[a] || (pl.get(a) ?? a) - (pl.get(b) ?? b)).forEach((i, k) => { r[i] = k }); return r }
/** Le score du dernier pays : vite, puis lent, deux secondes au bord, puis d'un coup (les temps de la musique). */
export function score(t) { const a = paysDe(D.dernier), J = a.jury, T1 = a.total, S1 = min(T1, max(J, D.gagne && D.classement.length > 1 ? PAYS[D.classement[1]].total : T1 - 1)); if (t < .6) return J; if (t < 10.6) return mix(J, S1, 1 - pow(1 - (t - .6) / 10, 1.7)); if (t < 12.4) return S1; return mix(S1, T1, cl((t - 12.4) / .7)) }
/** Où en est le dernier pays sur le fleuve : sur la ligne d'un pays quand il a exactement ses points. Personne devant : une descente droite. */
export function etape(s, devant) { const A = paysDe(D.dernier), L = devant.map((i) => PAYS[i].total), n = L.length; if (!n) return cl((s - A.jury) / max(1, A.total - A.jury)); let a = A.jury, k = 0; for (; k < n; k++) { if (s <= L[k]) return k + (L[k] > a ? (s - a) / (L[k] - a) : 1); a = L[k] } return n + .4 * cl((s - a) / max(1, A.total - a)) }
/** Des prénoms sur deux lignes au plus. */
export function lignes(noms) { const l = noms.length > 1 ? noms.map((n, i) => n + (i < noms.length - 2 ? ',' : i === noms.length - 2 ? ' et' : '')) : [...noms], m = Math.ceil(l.length / 2); return l.length < 3 ? [l.join(' ')] : [l.slice(0, m).join(' '), l.slice(m).join(' ')] }

/** Les pays le long du fleuve, le premier au plus près de l'océan ; à gauche, les neuf premiers. `vif` : le pays appelé ; `la(j)` : 0 à 1, il a descendu jusqu'à sa place. */
function descente(t, pts, rg, vif = -1, la = () => 1, [haut, ligne] = [456, 70]) {
  const n = max(1, PAYS.length - 1), z = 1.46, X0 = 668, Y0 = -12, d0 = dA + 26, d1 = dMer - 14, ordre = PAYS.map((_, j) => j).sort((a, b) => (a === vif) - (b === vif) || rg[b] - rg[a])
  FOND(); x.save(); x.translate(X0, Y0); x.scale(z, z); departement(.8); x.globalAlpha = .55; bassin(t, () => 1); x.globalAlpha = 1; ville(VILLES.find((v) => v.nom === 'Bordeaux'), z, 1, 32); x.restore()
  ordre.forEach((j) => { const l = la(j); if (l <= 0) return; const q = au(TRONC, mix(dA - 190, mix(d1, d0, rg[j] / n), l)), s = (cos(rg[j] * PI) * 45 * l + LF * z) / z, v = j === vif, e = v ? 1.25 : 1; x.save(); x.translate((q.x - sin(q.a) * s) * z + X0, (q.y + cos(q.a) * s) * z + Y0); x.scale(e, e); x.globalAlpha = (pts[j] ? 1 : .6) * min(1, l * 5); boite(-54, -23, 108, 46, 23, v ? JAUNE : NOIR); drapeau(PAYS[j].code, -24, 0, 28); T(round(pts[j]), 26, 0, 38, { al: 'c', f: 'n', c: v ? NUIT : CREME, max: 50 }); x.restore() })
  ordre.forEach((j) => { const P = PAYS[j], r = rg[j], a = cl(8.6 - r) * cl(la(j) * 3 - 2); if (a <= 0) return; const Y = haut + r * ligne, v = j === vif, c = v ? NUIT : CREME; x.save(); x.globalAlpha = a; if (v) boite(56, Y - 33, 620, 66, 33, JAUNE); T(round(r) + 1, 112, Y, 44, { al: 'd', f: 'n', c: v ? NUIT : '#9FB6E8' }); drapeau(P.code, 166, Y, 40); T(P.nom, 214, Y, 42, { c, max: 330 }); T(round(pts[j]), 646, Y, 54, { al: 'd', f: 'n', c }); x.restore() })
}
export function jury(t) {
  const pts = PAYS.map((p) => p.jury), r = rangs(pts), n = PAYS.length - 1, l = (i) => io(t, .1 + (n - r[i]) * .1, 1.9 + (n - r[i]) * .14)
  descente(t, pts, r, -1, l); T('Les points du jury', 74, 116, 62, { p: lin(t, .1, .6), max: 600 })
  lignes(GENS.filter((g) => g.jury).map((g) => g.nom)).forEach((s, i) => T(s, 78, 226 + i * 58, 42, { c: JAUNE, g: 600, max: 640, p: lin(t, .5 + i * .1, 1 + i * .1) }))
}
/** 1.69.1 : ceux qui ont mis 12 points à ce pays, en photo, sur une ligne de `large` ; leurs prénoms s'ils sont un ou deux. */
function donneurs(P, X, Y, r, large, p, q = 0) {
  const l = (P.douze ?? []).map((i) => GENS.findIndex((g) => String(g.id) === String(D.gens[i]?.id))).filter((k) => k >= 0); if (!l.length || p <= 0) return
  const u = (i) => bond(p, i * .12, .55 + i * .12) * (1 - q), ecart = min(2 * r + 24, (large - 4 * r - 24) / max(1, l.length - 1)); x.save(); x.globalAlpha *= 1 - q
  const e = u(0); if (e > 0) { x.save(); x.translate(X + r, Y); x.scale(e, e); rond(0, 0, r + 7, JAUNE); T('12', 0, 2, r * 1.15, { al: 'c', f: 'n', c: NUIT }); x.restore() }
  l.forEach((k, i) => visage(k, X + 3 * r + 24 + i * ecart, Y, r, GENS[k].c, { p: u(i + 1), an: 4 }))
  if (l.length < 3) { const X1 = X + 4 * r + 48 + (l.length - 1) * ecart; T(l.map((k) => GENS[k].nom).join(' et '), X1, Y, 44, { g: 600, p: cl(p - .4), max: X + large - X1 }) }
  x.restore()
}
/** Les points du public : `D.appels`, 4,1 s par pays. */
export function public_(t) {
  const d = 4.1, k = cl(floor(t / d), 0, max(0, D.appels.length - 1)), u = t - k * d, deja = new Set(D.appels.slice(0, k)), avant = PAYS.map((p, i) => p.jury + (deja.has(i) ? p.pub : 0)), i = D.appels[k]
  if (i === undefined) return descente(t, avant, rangs(avant), -1, () => 1, SOUS_DOUZE)
  const P = PAYS[i], apres = avant.slice(); apres[i] += P.pub
  const g = io(u, .7, 2), ra = rangs(avant), rb = rangs(apres), pts = avant.map((v, j) => mix(v, apres[j], j === i ? g : 1)), rg = ra.map((v, j) => mix(v, rb[j], io(u, .9, 2.4))); descente(t, pts, rg, i, () => 1, SOUS_DOUZE)
  const p = lin(u, .1, .4), q = lin(u, d - .3, d), gain = round(P.pub * g); T('Les points du public', 74, 90, 46, { g: 600 }); x.save(); x.globalAlpha = min(p, 1 - q); voile(P.code, 170, 236, 142, t, { am: 7 }); x.restore(); T(P.nom, 296, 208, 76, { p, q, max: 520 }); T(`+ ${gain} ${gain > 1 ? 'points' : 'point'}`, 296, 292, 62, { p, q, c: JAUNE, f: 'n' }); donneurs(P, 74, 396, 44, 602, (u - .8) / .7, q)
}
/** La remontée : le dernier pays descend vers l'océan et passe devant les autres (les huit derniers à rattraper). */
export function remontee(t0) {
  const t = max(0, t0), devant = D.devant.slice(-8), A = paysDe(D.dernier), s = score(t), n = devant.length, pl = etape(s, devant), st = (dBec - dA - 30) / max(1, n), pos = (v) => dA + 10 + v * st, da = pos(pl) + 130 * pas(t, 12.4, 14.6) * D.gagne, q = au(TRONC, da), v = au(TRONC, da + 40), z = mix(3.1, 2.5, pas(t, 9.5, 11))
  FOND(); x.save(); cam(mix(q.x, v.x, .6), mix(q.y, v.y, .6), z, 800, 600); departement(.9); x.globalAlpha = .42; bassin(t0, () => 1); x.globalAlpha = 1; const c = chemin(decale(TRONC, LF)); courant(c, A.c, 44, { b: da / TRONC.L, t: t0, v: 330 }); VILLES.forEach((w) => ville(w, z, devant.some((_, k) => abs(TRONC.l[w.i] - pos(k + 1)) < 130 && (k % 2 ? 1 : -1) === w.s) ? 0 : 1, 40))
  devant.forEach((j, k) => { const P = PAYS[j], a = au(TRONC, pos(k + 1)), S = k % 2 ? 1 : -1, off = (S > 0 ? 6 : 4) * LF + 26, X = a.x - sin(a.a) * off * S, Y = a.y + cos(a.a) * off * S, bat = s > P.total; x.strokeStyle = bat ? '#5870B8' : CREME; x.lineWidth = 3; x.setLineDash([9, 7]); x.beginPath(); x.moveTo(a.x - sin(a.a) * -3.6 * LF, a.y + cos(a.a) * -3.6 * LF); x.lineTo(a.x - sin(a.a) * 5.6 * LF, a.y + cos(a.a) * 5.6 * LF); x.stroke(); x.setLineDash([]); x.save(); x.translate(X, Y); x.scale(1 / z, 1 / z); x.globalAlpha = bat ? .5 : 1; boite(-150, -48, 300, 96, 48, NOIR); drapeau(P.code, -92, 0, 52); T(P.nom, -48, -17, 32, { max: 176 }); T(P.total, -48, 22, 44, { f: 'n', c: JAUNE }); x.restore() })
  const h = au(c, da); x.save(); x.translate(h.x, h.y); x.scale(1 / z, 1 / z); rond(0, 0, 92, CREME); x.beginPath(); x.arc(0, 0, 82, 0, TAU); x.clip(); if (IM.drapeaux[A.code]) x.drawImage(IM.drapeaux[A.code], -112, -84, 224, 168); x.restore(); x.restore()
  if (D.gagne) fete(t - 13, A.c, 70)
  const tete = paysDe(D.gagne ? D.classement[1] : D.classement[0]).total, reste = tete + 1 - round(s), fini = t > 13.2, enTete = D.gagne ? fini || reste <= 0 : false
  boite(1254, 56, 610, 330, 34, NOIR); drapeau(A.code, 1344, 128, 74); T(A.nom, 1418, 128, 84, { max: 410 }); T(round(s), 1294, 262, 190, { f: 'n', c: JAUNE }); T('points', 1604, 300, 46, { g: 600 })
  boite(1254, 408, 610, 86, 43, enTete ? JAUNE : fini ? '#2A3D85' : LOT[2]); T(enTete ? 'En tête !' : fini ? 'Arrêt avant la tête' : `encore ${max(1, reste)} pour gagner`, 1559, 451, 42, { al: 'c', c: fini && !enTete ? CREME : NUIT, max: 560 })
  if ((A.douze ?? []).length && t0 > .3) { boite(1254, 516, 610, 128, 40, NOIR); donneurs(A, 1282, 580, 42, 560, (t0 - .3) / .7) }
  if (t0 < 0) { x.globalAlpha = cl(-t0 / .5) * .94; boite(48, 56, 884, 860, 34, NOIR); x.globalAlpha = 1 }            // « À rattraper » s'écrit ici (temps.js)
}
/** Le vainqueur : tout le bassin à ses couleurs. Dans l'ouverture : le pays hôte, sans points. */
export function vainqueur(t0) {
  const h = D.hote >= 0, t = t0 * (h ? 1.7 : 1.45), E = paysDe(h ? D.hote : D.classement[0]); FOND(); x.save(); VUE(); departement(.8); x.globalAlpha = .3; bassin(t, () => 1); x.globalAlpha = 1
  HUIT().forEach((r) => courant(r.c, [E.c[r.k % 3]], LF + 5, { b: io(t, r.k * .06, 2 + r.k * .06) * .999, t, v: 260 })); const M = decale(TRONC, LF), j = pres(TRONC, mo([-.58, 44.95])), j0 = pres(TRONC, mo([1.4, 43.52])), fin = floor((M.length - 1) * io(t, .5, 2.9)), cr = io(t, 2, 3.6); evase(M, E.c, (i) => i < j ? mix(26, 112, pas(i, j0 * .5, j)) : 112 + 300 * cr * pow((i - j) / (M.length - j), 1.1) * 1.6, 0, fin)
  x.restore(); if (!h) fete(t - 2.6, [...E.c, JAUNE], 80)
  T(E.nom, 74, 640, 190, { p: lin(t, 1.6, 2.1), max: 780 }); if (h) { T('le pays hôte', 80, 790, 76, { c: JAUNE, p: lin(t, 2.1, 2.5) }); return }
  T(`${E.total} points`, 80, 800, 110, { f: 'n', c: JAUNE, p: lin(t, 2.1, 2.5) }); T('a gagné la soirée', 80, 906, 50, { g: 600, p: lin(t, 2.4, 2.9) })
}
/** « Ce soir » : le bassin se dessine, puis le nom de la soirée (à 3,5 s, sur les cuivres). */
export function soir(t) {
  FOND(); x.save(); VUE(); departement(lin(t, 4.4, 5.4)); const F = HUIT(); bassin(t, (k) => io(t, .2 + k * .28, 3.4 + k * .28), io(t, 0, 3.8)); F.forEach((r) => nomFleuve(r, lin(t, 2.2 + r.k * .3, 2.8 + r.k * .3))); VILLES.forEach((v, i) => ville(v, .93, lin(t, 3 + i * .3, 3.4 + i * .3))); x.restore()
  T('Ce soir,', 74, 424, 112, { p: lin(t, .3, .8) }); T('tout coule', 74, 540, 84, { p: lin(t, 1.1, 1.6) }); T('vers la Garonne', 74, 630, 64, { p: lin(t, 1.4, 1.9), c: JAUNE, max: 640 })
  const [a, b] = D.titre.length > 1 ? D.titre : [D.titre[0] ?? '', '']; T(a, 74, 800, 104, { p: lin(t, 3.5, 3.9), max: 740 }); T(b, 78, 908, 60, { p: lin(t, 3.8, 4.2), max: 740, c: JAUNE })
}

/** Un visage à la source de sa rivière ; à partir du dix-septième, deux par rivière. */
const source = (F, k) => { const r = F[k % F.length], [X, Y] = r.c.p[0], e = k >= F.length ? F.length > 8 ? 74 : 96 : 0; return [X + (X > 700 ? e : -e * .7), Y - (X > 700 ? 0 : e * .7)] }
/** L'hymne, les invités : `t` compte les invités (2,4 : le troisième, à 40 % de son temps). */
export function invites(t) {
  const n = cl(floor(t), 0, max(0, GENS.length - 1)), u = cl(t - n), s = u * 2.05, F = bassinDe(GENS.length), rg = F.length > 8 ? 34 : 44, coule = F.map(() => 0); GENS.forEach((g, i) => { const v = i < n ? 1 : i === n ? io(u, 0, .95) : 0, k = g.k % F.length; coule[k] = max(coule[k], v) })
  const seul = new Set(GENS.map((g) => g.k % F.length))
  FOND(); x.save(); VUE(); departement(.8); bassin(t * 2.05, (k) => seul.has(k) ? coule[k] : 1, 1, { F, pale: (k) => !seul.has(k) }); VILLES.forEach((v) => v.nom !== 'Marmande' && !(v.nom === 'Agen' && F.length > 8) && ville(v, .93, 1)); GENS.forEach((g, i) => { if (i > n) return; const [X, Y] = source(F, g.k); visage(i, X, Y, rg, g.c, { p: i < n ? 1 : bond(s, .0, .45), an: 4 }) }); x.restore()
  const g = GENS[n]; if (!g) return
  const p = lin(s, .05, .35), q = lin(s, 1.83, 2.05), ph = (IM.photos[n] ?? []).slice(0, 4), y = ph.length ? -110 : 0; visage(n, 236, 420 + y, 150, g.c, { p: bond(s, .0, .4) * (1 - q), an: 9 }); T(g.nom, 74, 690 + y, 116, { p, q, max: 700 }); T(g.jury ? 'au jury' : 'avec le public', 80, 790 + y, 48, { p, q, g: 600, c: g.c })
  ph.forEach((i, j) => { const e = bond(s, .35 + j * .16, .75 + j * .16) * (1 - q), l = 158, h = 210, X = 74 + j * 178; if (e <= 0) return; x.save(); x.translate(X + l / 2, 890); x.scale(e, e); R(-l / 2 - 6, -h / 2 - 6, l + 12, h + 12, CREME); x.beginPath(); x.rect(-l / 2, -h / 2, l, h); x.clip(); couvrir(i, -l / 2, -h / 2, l, h); x.restore() })
}

let confluents = null
/** Les quatre confluents des jumeaux : le Lot et la Garonne, le Tarn et l'Aveyron… */
function lesConfluents() {
  if (confluents) return confluents
  const TA = rejoint(TRONC, 'Tarn', 2 * LF), f = (c, nom) => { const a = chemin(decale(c, -7)), b = rejoint(c, nom, 7), i = b.p.findIndex((q, i) => { const v = a.p[pres(a, q)]; return i > 5 && hypot(q[0] - v[0], q[1] - v[1]) < 15 }); return { a, b, p: b.p[max(0, i)] } }
  return confluents = [f(TRONC, 'Ariège'), f(TA, 'Aveyron'), f(TRONC, 'Lot'), f(TRONC, 'Dordogne')]
}
/** Les jumeaux de vote : deux courants séparés se rejoignent, un duo après l'autre ; ils reviennent tant que l'écran est là. */
export function jumeaux(t) {
  const d = 4.1, J = D.duos, N = J.length, C = lesConfluents(); if (!N) { FOND(); x.save(); VUE(); departement(.8); x.globalAlpha = .4; bassin(t, () => 1); x.restore(); T('Les jumeaux de vote', 74, 420, 80, { max: 760 }); T(D.prets ? 'Pas assez de chansons notées en commun' : '', 78, 530, 44, { g: 600, c: JAUNE, max: 760 }); return }
  const tour = floor(t / d), k = tour % N, s = (tour + 1) % N, u = t - tour * d, m = N > 1 ? io(u, 3.3, d) : 0, P = C[k % 4].p, Q = C[s % 4].p, z = 4.2 - 2.1 * sin(m * PI) * (k % 4 === s % 4 ? 0 : 1); FOND(); x.save(); cam(mix(P[0], Q[0], m), mix(P[1], Q[1], m), z, 1230, 560); departement(.9); x.globalAlpha = .16; bassin(t, () => 1, 1, { reflet: 0 }); x.globalAlpha = 1
  const montres = m > .3 && k !== s ? (k % 4 === s % 4 ? [[s, u - d + .5]] : [[k, u], [s, u - d + .5]]) : [[k, tour && N > 1 ? u + .5 : u]]
  for (const [i, e] of montres) { const c = C[i % 4], v = J[i]; for (const [q, g] of [[c.a, v.a], [c.b, v.b]]) { const j = q.l[pres(q, c.p)], a0 = max(0, j - 190), b0 = j - 190 + 420 * io(e, 0, 2.2), col = GENS[g]?.c ?? CREME; courant(q, [col], 14.6, { a: max(.0001, a0 / q.L), b: min(.9999, max(a0, b0) / q.L), t, v: 90 }); const h = au(q, j - 92); x.save(); x.translate(h.x, h.y); x.scale(1 / z, 1 / z); if (GENS[g]) visage(g, 0, 0, 104, col, { p: bond(e, .25, .85) * (i === k ? 1 - pas(m, 0, .5) : 1), an: 8 }); x.restore() } }
  x.restore()
  const v = J[k], q = N > 1 ? lin(u, 3.25, 3.6) : 0, p = N > 1 || t < d ? lin(u, .5, .9) : 1, A = GENS[v.a]?.nom ?? '', B = GENS[v.b]?.nom ?? '', o = min(p, 1 - q)
  T('Les jumeaux de vote', 74, 96, 56, { g: 600, fond: NUIT }); if (D.selfies) T('Un selfie à deux, avec votre téléphone', 74, 168, 38, { g: 600, c: JAUNE, fond: NUIT, max: 760 })
  if (v.selfie && o > 0) { const L = 830, h = 470, i = v.selfie, e = min(L / i.width, h / i.height), l = i.width * e, y = i.height * e; x.save(); x.globalAlpha = o; R(56 + (L - l) / 2 - 8, 230 + (h - y) / 2 - 8, l + 16, y + 16, CREME); x.drawImage(i, 56 + (L - l) / 2, 230 + (h - y) / 2, l, y); x.restore() }
  boite(56, 730, 830, 300, 34, `rgba(12,23,66,${(.92 * o).toFixed(3)})`); if (v.reciproques) { T(`${A} et ${B}`, 96, 806, 66, { p, q, max: 750 }); T(v.tranche, 96, 910, 84, { p, q, c: JAUNE, max: 750 }); T('réciproques', 100, 988, 38, { p, q, g: 600 }) } else { T(`${A} a pour jumeau`, 98, 784, 42, { p, q, g: 600, max: 750 }); T(B, 96, 856, 70, { p, q, max: 750 }); T(v.tranche, 96, 960, 76, { p, q, c: JAUNE, max: 750 }) }
}
