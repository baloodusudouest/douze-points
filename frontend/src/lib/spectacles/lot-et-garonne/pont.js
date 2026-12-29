// Le pont-canal d'Agen et ses vingt-trois arches : l'accueil, les arrivées, le mode d'emploi, le départ, le podium, notre pays.
import { note } from '../../pays.js'
import { x, D, GENS, PAYS, IM, W, H, PI, TAU, sin, abs, min, max, floor, pow, cl, mix, lin, pas, io, so, bond, NUIT, CREME, JAUNE, PIERRE, OMBRE, LOT, GARONNE, EAUX, NA, PA, chemin, coude, au, courant, onde, T, R, rond, boite, couvrir, drapeau, voile, visage, pont, peniche, arche, fete } from './outils.js'

const B = '#FFFFFF', YP = 420, HP = 206
export const FOND = () => R(0, 0, W, H, NUIT)
/** Une rivière calme, au bas de l'écran. */
export function riviere(t, y = 700, n = 8, h = 50) { for (let i = 0; i < n; i++) courant(onde(-60, W + 60, y + i * h, t + i * .22, 12, 420, i * .3), [EAUX[(n - 1 - i) % 8]], h - 5, { t, b: 1 }) }

export function essai(t) { FOND(); const c = coude([[-140, 900], [630, 900, 170], [630, 150, 330], [1290, 150, 330], [1290, 900, 170], [W + 140, 900]]); courant(c, EAUX, 200, { b: io(t, 0, 1.6), t }); const son = D.variante === 'son'; T(son ? 'Tu entends ?' : 'Essai du salon', 960, 560, 74, { al: 'c', p: lin(t, .8, 1.3), max: 440 }); T(son ? 'Réponds sur le téléphone' : 'L’image arrive', 960, 660, 42, { al: 'c', c: JAUNE, g: 600, p: lin(t, 1.1, 1.6), max: 440 }) }
export function preparation(t) {
  if (D.variante === 'son' || D.variante === 'image') return essai(t)
  FOND()
  if (D.variante === 'devoilement') { rond(1720, 190, 104 * bond(t, .2, .9), CREME); pont(470, 206, t); riviere(t, 712, 8, 52); x.save(); x.globalAlpha = .75; for (let i = 0; i < 5; i++) boite(1720 - (110 - i * 14) + sin(t * 1.6 + i) * 12, 734 + i * 52, 220 - i * 28, 11, 5, CREME); x.restore(); peniche(W + 160 - (t * 130 + 420) % (W + 320), 474); T('Le dévoilement', 74, 160, 118, { max: 1480, p: lin(t, .3, .8) }); T('se prépare', 74, 290, 118, { p: lin(t, .5, 1), c: JAUNE }); return }
  pont(430, 236, t, { tablier: io(t, 0, 1.2), ouvre: (i) => bond(t, .5 + i * .07, 1.1 + i * .07) }); x.save(); x.translate(0, 420 * (1 - so(t, .9, 2.4))); riviere(t, 712, 8, 52); x.restore(); peniche(-160 + (t * 150 + 20) % (W + 320), 434); T('La soirée se prépare', 74, 170, 128, { p: lin(t, .6, 1.2), max: 1760 }); T('L’eau monte sous le pont.', 80, 292, 46, { c: JAUNE, g: 600, p: lin(t, 1, 1.6) })
}

// ── L'accueil : chaque invité ouvre une arche, son courant rejoint la rivière ──
const ecart = () => min(55, 440 / max(1, GENS.length - 1))
function voieInvite(k, t) { const X = PA * ((k % NA) + .5), y = 1044 - k * ecart(), q = coude([[X, 497], [X, y, 56], [820, y]]).p.slice(); if (X > 760) q.splice(0, q.length, ...coude([[X, 497], [X, y, 40], [X + 60, y]]).p); for (let u = q.at(-1)[0] + 24; u < W + 80; u += 24) q.push([u, y + 9 * cl((u - 820) / 380) * sin((u - 820) / 150 - t * 1.4)]); return chemin(q) }
export const qrCoin = (a = 1) => { if (!IM.qr || a <= 0) return; x.save(); x.globalAlpha *= a; R(1706, 866, 190, 190, B); x.drawImage(IM.qr, 1720, 880, 162, 162); x.restore() }
// (ces lectures ont leur fonction : esbuild écrit mal `?.()` dans la valeur par défaut d'un paramètre)
const arrive = (i) => D.direct?.venu?.(i) ?? 0, qrEnGrand = () => D.direct?.grand?.() ?? 1
export function accueil(t, venu = arrive, { titre = lin(t, .3, 1.2), bateau = true, grand = qrEnGrand() } = {}) {
  R(0, 0, W, H, NUIT); if (bateau) peniche(-160 + (t * 74 + 500) % (W + 320), YP + 4)
  for (let i = 0; i < 4; i++) courant(onde(-60, W + 60, 760 + i * 78, t, 14, 520, i), ['#1E3178'], 34, { t, reflet: .22, b: 1 })
  pont(YP, HP, t); const n = GENS.length, e = ecart(), l = min(50, e - 4)
  GENS.map((g, i) => [g, i]).sort((a, b) => a[0].k - b[0].k).forEach(([g, i]) => { const p = venu(i), k = g.k; if (p <= 0) return; const c = voieInvite(k, t); rond(PA * ((k % NA) + .5), 497, 25 * cl(p * 8), g.c); courant(c, [g.c], l, { b: cl(p), t }); if (p > .75) { const a = au(c, c.L * mix(.62, .80, (n - 1 - k) / max(1, n - 1))), o = so(p, .75, 1); x.save(); x.translate(a.x, a.y); x.rotate(a.a); x.globalAlpha *= o; T(g.nom, 0, 0, min(36, l * .8), { al: 'c', c: NUIT, max: 320 }); x.restore() } })
  if (titre > 0) { T('Bienvenue', 74, 132, 150, { p: titre }); T('Chaque arrivée ouvre une arche.', 80, 268, 42, { c: JAUNE, p: titre * 1.3 - .3 }); T('Son courant rejoint la Garonne.', 80, 322, 38, { g: 600, p: titre * 1.5 - .5 }) }
  const q = grand * bond(t, .8, 1.4); if (q > 0 && IM.qr) { x.save(); x.translate(1690, 210); x.scale(q, q); R(-160, -160, 320, 320, B); x.drawImage(IM.qr, -136, -136, 272, 272); x.restore(); T('Scanne', 1500, 264, 36, { al: 'd', p: q }); T('pour entrer', 1500, 308, 36, { al: 'd', c: JAUNE, p: q }) }
  if (!IM.qr && titre > 0) T('Le QR code ne répond pas.', 1846, 268, 36, { al: 'd', c: JAUNE, g: 600 })
  if (grand < 1) qrCoin(1 - grand)
}

// ── L'arrivée : la grande arche au milieu, ses photos de chaque côté ──
const ARCHES = [[-732, 316, 372], [-380, 316, 372], [0, 372, 316], [380, 316, 372], [732, 316, 372]].map(([d, l, haut]) => ({ X: 960 + d, l, haut })), PIED = 880
const ouverture = (a, m = 0) => { x.beginPath(); x.moveTo(a.X - a.l / 2 - m, PIED); x.lineTo(a.X - a.l / 2 - m, a.haut + a.l / 2); x.arc(a.X, a.haut + a.l / 2, a.l / 2 + m, PI, TAU); x.lineTo(a.X + a.l / 2 + m, PIED); x.closePath() }
/** Une photo derrière son rideau d'eau : `v` monte (0 à 1, l'arche se remplit), `d` descend (0 à 1, la photo paraît) ; sans photo, l'eau reste. */
function archePhoto(a, peindre, C, v, d, t, zoom = 1) {
  const h = PIED - a.haut; ouverture(a, 13); x.fillStyle = CREME; x.fill(); ouverture(a, 7); x.fillStyle = v > 0 ? C : OMBRE; x.fill(); if (v <= 0) { ouverture(a); x.fillStyle = NUIT; x.fill(); return } x.save(); ouverture(a); x.clip(); R(a.X - a.l / 2, a.haut, a.l, h, NUIT)
  if (!peindre) d = 0; else if (d > 0) { const l = a.l * zoom, g = h * zoom; peindre(a.X - l / 2, PIED - g, l, g) }
  const haut = d > 0 ? mix(a.haut - 30, PIED + 30, d) : mix(PIED + 30, a.haut + (peindre ? -30 : 46), v); x.fillStyle = C; x.beginPath(); x.moveTo(a.X - a.l / 2, PIED + 40); for (let u = 0; u <= a.l; u += 12) x.lineTo(a.X - a.l / 2 + u, haut + 12 * sin(u / 34 + t * (peindre ? 7 : 2.4))); x.lineTo(a.X + a.l / 2 + 2, haut); x.lineTo(a.X + a.l / 2 + 2, PIED + 40); x.fill()
  x.strokeStyle = '#FFFFFF'; x.globalAlpha = .35; x.lineWidth = 6; x.lineCap = 'round'; x.setLineDash([60, 130]); x.lineDashOffset = -t * (peindre ? 620 : 160); for (let i = 1; i < 5; i++) { x.beginPath(); x.moveTo(a.X - a.l / 2 + i * a.l / 5, haut + 34 + 26 * (i % 2)); x.lineTo(a.X - a.l / 2 + i * a.l / 5, PIED + 40); if (haut < PIED - 60) x.stroke() } x.restore()
}
/** Le grand pont-canal, d'un bord à l'autre : pierre, canal, bande d'eau. */
function grandPont(t, C, eau) { R(0, 262, W, PIED - 262, PIERRE); R(0, 262, W, 34, '#3FB6A8'); if (eau > 0) { R(mix(W, 0, eau), 262, W * eau, 34, C); rond(mix(W, 0, eau), 279, 17, C) } x.save(); x.strokeStyle = CREME; x.globalAlpha = .7; x.lineWidth = 5; x.lineCap = 'round'; x.setLineDash([80, 210]); x.lineDashOffset = t * 260; x.beginPath(); x.moveTo(0, 279); x.lineTo(W, 279); x.stroke(); x.restore(); R(0, 296, W, 10, CREME) }
/** L'arrivée de l'invité `i` : `u` : son heure, `v` : la vitesse (1 : seul, plus : à plusieurs). */
function arriveePont(i, u, t, v = 1) {
  const g = GENS[i], C = g.c, h = u * v, ph = IM.photos[i] ?? []; R(0, PIED, W, H - PIED, NUIT); for (let j = 0; j < 4; j++) courant(onde(-60, W + 60, 912 + j * 46, t, 9, 420, j * .4), [j % 2 ? C : CREME], 40, { t, b: v > 1 ? 1 : so(u, .2 + j * .1, 1.6 + j * .1) })
  grandPont(t, C, io(h, 0, 2)); if (v === 1) peniche(mix(W + 160, -260, lin(u, .1, 5.6)), 268, C === LOT[2] ? LOT[0] : LOT[2])
  ARCHES.forEach((a, j) => {
    const m = j === 2, o = abs(j - 2), s = m ? 1.7 : 3 + (o - 1) * .8 + (j > 2 ? .35 : 0), img = m ? IM.portraits[i] : ph[[2, 0, 0, 1, 3][j]]
    const peindre = img ? (X, Y, L, Hh) => couvrir(img, X, Y, L, Hh) : m ? (X, Y, L, Hh) => { R(X, Y, L, Hh, NUIT); T((g.nom || '?').slice(0, 1).toUpperCase(), X + L / 2, Y + Hh * .55, 260, { al: 'c', c: C }) } : null
    archePhoto(a, peindre, C, io(h, s, s + .55), io(h, s + .6, s + 1.3), t, 1.02 + .012 * max(0, u - s / v))
  })
}
/** Le nom, au-dessus du pont. */
const nomArrivee = (i, p, q = 0) => { const g = GENS[i], l = T(g.nom, 74, 118, 146, { p, q, max: 1150 }); T(g.jury ? 'entre au jury' : 'vote avec le public', 1846, 146, 58, { al: 'd', p: p * 1.4 - .4, q, c: g.c, g: 600, max: 1700 - l }) }
/** Une ou plusieurs arrivées, en treize secondes ; à la fin, le courant de chacun rejoint la rivière de l'accueil. */
export function arrivee(t) {
  const A = D.arrivants, n = A.length; if (!n) return accueil(t + 3)
  const ordre = new Map(A.map((i, j) => [i, j])), venu = (i) => ordre.has(i) ? io(t, 11.7 + ordre.get(i) * .5 / n, 12.45 + ordre.get(i) * .5 / n) : arrive(i), fin = () => accueil(t + 9, venu, { titre: 1, grand: 0 })
  if (n === 1) {
    // à la fin, tout ce pont rentre dans son arche du pont de l'accueil
    const i = A[0], z = io(t, 10.8, 12), e = mix(1, .028, z); if (z > 0) fin(); if (z >= 1) return
    x.save(); x.translate(mix(960, PA * ((GENS[i].k % NA) + .5), z), mix(540, 560, z)); x.scale(e, e); x.beginPath(); x.roundRect(-960, -540, W, H, 500 * min(1, z * 3)); x.clip(); x.translate(-960, -540); FOND(); arriveePont(i, t, t); nomArrivee(i, lin(t, 2.6, 3.2)); x.restore(); qrCoin(1); return
  }
  // le pont continue : on passe d'une travée à la suivante, un invité par travée
  const d = min(2.6, 11 / n), k = floor(t / d), u = t - k * d, v = 5.6 / d, g = k && u < .25 * d ? io(u, 0, .25 * d) : 1; if (k > n || k === n && g >= 1) return fin()
  FOND(); if (g < 1) { x.save(); x.translate(-g * W, 0); arriveePont(A[k - 1], d + u, t, v); x.restore() }
  x.save(); x.translate((1 - g) * W, 0); if (k < n) arriveePont(A[k], u + .12 * d, t, v); else { x.beginPath(); x.rect(0, 0, W, H); x.clip(); fin() } x.restore()
  if (k < n) nomArrivee(A[k], lin(u, .22 * d, .4 * d), lin(u, d * .89, d)); qrCoin()
}

export function modeEmploi(t0) {
  // une boucle de neuf secondes, sans saut : la note revient à son départ
  const t = t0 < 9 ? t0 : 2 + (t0 - 2) % 7, P = PAYS.slice(0, 4), E = P[1] ?? P[0]
  FOND(); T('Comment ça marche', 960, 108, 96, { al: 'c', p: lin(t0, .1, .6), max: 1500 }); const X = [330, 960, 1590]
  X.forEach((cx, k) => { courant(arche(cx - 250, 500, 210, 1100), [EAUX[k * 2], EAUX[k * 2 + 1]], 44, { b: io(t0, .2 + k * .3, 1.5 + k * .3), t: t0 }); T(['Note', 'Range', 'Envoie'][k], cx, 470, 84, { al: 'c', p: lin(t0, .9 + k * .3, 1.4 + k * .3), max: 370 }) })
  if (!E) return
  const v = mix(12, 17.5, pas(t, 2, 3.4)) - 1.5 * pas(t, 4.4, 5.2) + 2.5 * pas(t, 6.2, 7) - 6.5 * pas(t, 8.2, 9), a = so(t0, 1.2, 1.7); x.globalAlpha = a; drapeau(E.code, 330, 580, 74); T((round5(v)).toFixed(1).replace('.', ','), 330, 720, 150, { al: 'c', f: 'n', c: JAUNE }); boite(160, 820, 340, 22, 11, '#2A3D85'); boite(160, 820, 340 * v / 20, 22, 11, LOT[2]); rond(160 + 340 * v / 20, 831, 26, CREME); x.globalAlpha = 1; T('chaque chanson sur 20', 330, 930, 32, { al: 'c', g: 600, p: a })
  const mv = pas(t, 3, 3.8) - pas(t, 5.6, 6.4), y = [mv, mix(1, 0, mv), 2, 3]; P.forEach((c, j) => { const b = so(t0, 1.5 + j * .1, 2 + j * .1); if (b <= 0) return; const Y = 580 + y[j] * 84; x.globalAlpha = b; boite(785, Y - 35, 350, 70, 35, j === 1 ? LOT[1] : '#2A3D85'); T([12, 10, 8, 7][Math.round(y[j])], 850, Y, 52, { al: 'c', f: 'n', c: j === 1 ? NUIT : JAUNE }); drapeau(c.code, 925, Y, 40); T(c.nom, 965, Y, 30, { c: j === 1 ? NUIT : CREME, max: 150 }); x.globalAlpha = 1 }); T('12, 10, 8, 7… jusqu’à 1', 960, 930, 32, { al: 'c', g: 600, p: lin(t0, 1.8, 2.3) })
  const f = (t0 - 2.2) % 3.2; if (t0 > 2.2) for (let j = 0; j < 4; j++) courant(coude([[1500 + j * 60, 850], [1500 + j * 60, 560]]), [EAUX[4 + j]], 40, { a: io(f, .9 + j * .08, 2.2 + j * .08), b: io(f, j * .08, 1.4 + j * .08), t: t0 }); T('ce classement compte', 1590, 930, 32, { al: 'c', g: 600, p: lin(t0, 2.1, 2.6) })
}
const round5 = (v) => Math.round(v * 2) / 2
/** Un cadran : `r` secondes sur `n`. */
function cadran(X, Y, R_, px, l, r, n, c) { x.strokeStyle = '#2A3D85'; x.lineWidth = l; x.lineCap = 'butt'; x.beginPath(); x.arc(X, Y, R_, 0, TAU); x.stroke(); x.strokeStyle = c; x.lineCap = 'round'; x.beginPath(); x.arc(X, Y, R_, -PI / 2, -PI / 2 + TAU * cl(r / n, .001, .9999)); x.stroke(); T(Math.ceil(r), X, Y, px, { al: 'c', f: 'n' }) }
export function depart(t) {
  FOND(); riviere(t, 860, 5, 52); const n = max(1, GENS.length), p = min(240, W / n), X0 = (W - p * n) / 2, l = p * .417, r = min(76, p * .32); R(0, 380, W, 26, '#3FB6A8'); R(0, 406, W, 10, CREME); R(0, 416, W, 420, PIERRE); R(0, 432, W, 7, OMBRE); peniche(-160 + (t * 170) % (W + 320), 386, LOT[2])
  GENS.forEach((g, k) => { const X = X0 + p * (k + .5), o = bond(t, .3 + k * .96 / n, .9 + k * .96 / n), h = 260 + 100 - l; x.fillStyle = g.c; x.beginPath(); x.moveTo(X - l, 837); x.lineTo(X - l, 837 - h * o); x.ellipse(X, 837 - h * o, l, l * o, 0, PI, TAU); x.lineTo(X + l, 837); x.fill(); visage(k, X, 592 + (1 - o) * 200, r, NUIT, { p: o, an: 0 }); const e = lin(t, .9 + k * .96 / n, 1.3 + k * .96 / n); if (p > 150) T(g.nom, X, 744, 40, { al: 'c', c: NUIT, p: e, max: l * 1.85 }); else { x.save(); x.translate(X, 738); x.rotate(-PI / 2); T(g.nom, 0, 0, min(40, l * 1.1), { al: 'c', c: NUIT, p: e, max: 176 }); x.restore() } })
  T('Tout le monde est là', 74, 140, 118, { p: lin(t, .2, .8), max: 1450 }); const s = D.direct?.reste?.() ?? null
  if (s === null) { T('On commence bientôt', 80, 270, 48, { c: JAUNE, g: 600, p: lin(t, .8, 1.3) }); return }
  T('On commence dans', 1600, 270, 42, { al: 'd', c: JAUNE, g: 600, p: lin(t, .8, 1.3) }); cadran(1750, 185, 118, 124, 22, s, 30, LOT[1])
}
export function debout(t) {
  // les arches dansent, à 120 battements par minute
  FOND(); const n = max(1, GENS.length), p = min(226, 1800 / n), X0 = (W - p * n) / 2, l = p * .752, bt = t * 2, frappe = pow(1 - (bt % 1), 2); GENS.forEach((g, k) => { const X = X0 + k * p, h = 260 + 120 * abs(sin(bt * PI * .5 + k * .8)) + 40 * frappe * (k % 2 ? 1 : .4), b = io(t, k * .64 / n, .9 + k * .64 / n), r = min(52, l * .3); courant(arche(X + (p - l) / 2, l, 1040 - h * b, 1100), [g.c, CREME, g.c], l * .282, { t, b: 1, v: 700 }); visage(k, X + p / 2, 1040 - h * b + l * .576 + 14 * frappe, r, g.c, { p: b, an: 4 }) })
  T('Tout le monde', 74, 150, 140, { max: 1400, p: lin(t, .2, .7) }); T('debout !', 74, 320, 180, { c: JAUNE, p: lin(t, .5, 1) }); T('Les jumeaux de vote arrivent.', 80, 462, 44, { g: 600, p: lin(t, .9, 1.4) }); const s = D.direct?.reste?.() ?? max(0, 10 - t); cadran(1690, 235, 142, 170, 24, s, 10, LOT[2])
}
export function podium(t) {
  const C = D.classement, un = PAYS[C[0]]; FOND(); riviere(t, 948, 4, 42); if (un) fete(t - 7, [...un.c, JAUNE, LOT[1]], 90); [[2, 1500, 300, 1], [1, 420, 205, 3], [0, 960, 90, 5.8]].forEach(([k, X, haut, d]) => { const p = PAYS[C[k]], l = k ? 400 : 460, b = io(t, d, d + 1.3); if (!p || b <= 0) return; courant(arche(X - l / 2, l, haut, 926), p.c, k ? 72 : 92, { b, t }); const r = l / 2 - (k ? 36 : 46), y = haut + r + 80, h = k ? 170 : 205; x.save(); x.globalAlpha = so(t, d + .8, d + 1.2); voile(p.code, X, y, h, t, { am: 7 }); x.restore(); T(p.nom, X, y + h / 2 + 62, k ? 54 : 70, { al: 'c', p: lin(t, d + 1, d + 1.4), max: 2 * r - 40 }); T(p.total, X, y + h / 2 + (k ? 145 : 165), k ? 92 : 124, { al: 'c', f: 'n', c: JAUNE, p: lin(t, d + 1.2, d + 1.6) }); if (y + h / 2 + 240 < 900) T(['1er', '2e', '3e'][k], X, 868, 54, { al: 'c', g: 600, p: lin(t, d + 1.2, d + 1.6) }) })
  T('Le podium', 74, 88, 62, { p: lin(t, .1, .6) })
}
export function notrePays(t0) {
  const L = D.notres, d = 4.6, k = floor(t0 / d) % max(1, L.length), p = L[k]; FOND(); riviere(t0, 960, 3, 42); if (!p) return; const t = L.length > 1 ? t0 % d : t0
  courant(coude([[-140, 880], [150, 880, 60], [150, 190, 330], [810, 190, 330], [810, 936]]), p.c, 130, { b: io(t, .1, 1.7), t }); x.save(); x.globalAlpha = so(t, 1.2, 1.7); voile(p.code, 480, 560, 260, t, { am: 12 }); x.restore(); T(p.nom, 480, 770, 62, { al: 'c', p: lin(t, 1.4, 1.8), max: 470 })
  T('Et notre pays ?', 960, 200, 108, { p: lin(t, .3, .8), max: 900 }); T('On ne vote pas pour son propre pays,', 966, 320, 42, { g: 600, p: lin(t, 1.4, 1.9), max: 880 }); const vu = p.moyenne !== null && p.moyenne !== undefined; T(vu ? 'mais le salon l’a noté.' : 'et personne ne l’a noté.', 966, 378, 42, { g: 600, p: lin(t, 1.6, 2.1) }); if (!vu) return
  const e = so(t, 1.8, 3), l = T(note(e >= 1 ? p.moyenne : round5(p.moyenne * e)), 960, 590, 300, { f: 'n', c: JAUNE, p: lin(t, 1.7, 2.1), max: 560 }); T('sur 20', 984 + l, 650, 74, { max: 1870 - 984 - l, p: lin(t, 2.4, 2.8) }); T('la note moyenne de la soirée', 966, 800, 46, { c: JAUNE, g: 600, p: lin(t, 2.8, 3.2) }); if (p.place) T(`${p.place === 1 ? '1re' : `${p.place}e`} place d’après les notes, sur ${p.sur}`, 966, 868, 42, { g: 600, p: lin(t, 3, 3.4), max: 880 })
}
