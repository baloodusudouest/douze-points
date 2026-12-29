// L'hymne et le reste : le défilé (l'île au milieu du fleuve), les grands pays, tous ensemble, le « 12 », l'écluse, le compte à rebours.
import { x, D, GENS, PAYS, IM, W, H, PI, TAU, sin, cos, abs, min, max, floor, pow, cl, mix, lin, pas, io, so, bond, alea, NUIT, CREME, JAUNE, PIERRE, OMBRE, LOT, GARONNE, EAUX, coude, souple, decale, au, trait, courant, onde, T, R, rond, voile, visage, arche, chiffre } from './outils.js'
import { FOND, riviere } from './pont.js'

const B = '#FFFFFF'
// Cinq familles, d'après ce que le pays évoque ; toujours dans les couleurs de son drapeau. `vif` monte et descend doucement : jamais d'éclair.
const LUMIERES = { aurore: ['se', 'no', 'fi', 'is', 'ee', 'lv', 'lt', 'by', 'ru'], soleil: ['gr', 'it', 'es', 'cy', 'hr', 'am', 'ua', 'mt', 'il', 'tr', 'ma', 'au', 'az', 'mk', 'md', 'mc', 'kz'], phares: ['pt', 'ie', 'gb', 'nl', 'dk', 'pl', 'al'], sommets: ['ch', 'at', 'ad', 'ge', 'si', 'sk', 'bg', 'me', 'ba', 'li', 'xk', 'sm'], ville: ['fr', 'de', 'be', 'cz', 'hu', 'lu', 'ro', 'rs'] };
const lumiereDe = (code) => Object.keys(LUMIERES).find((k) => LUMIERES[k].includes(String(code ?? '').toLowerCase())) || 'ville';
const rgba = (c, a) => { const n = parseInt(c.slice(1), 16); return `rgba(${n >> 16},${n >> 8 & 255},${n & 255},${cl(a).toFixed(3)})`; };
const vives = (C) => [...new Set(C)].filter((c) => c !== '#05060d');
/** Un faisceau : un cône qui part de X, Y vers l'angle `an`. */
function faisceau(X, Y, an, ouv, L, c, a) { const g = x.createRadialGradient(X, Y, 0, X, Y, L); g.addColorStop(0, rgba(c, a)); g.addColorStop(.55, rgba(c, a * .5)); g.addColorStop(1, rgba(c, 0)); x.fillStyle = g; x.beginPath(); x.moveTo(X, Y); x.arc(X, Y, L, an - ouv, an + ouv); x.closePath(); x.fill(); }
const phare = (X, Y, e, c, sens) => { x.save(); x.translate(X, Y); x.scale(e, e); x.fillStyle = CREME; x.beginPath(); x.moveTo(-26, 0); x.lineTo(-17, -170); x.lineTo(17, -170); x.lineTo(26, 0); x.fill(); x.fillStyle = c; for (const y of [-40, -96, -152]) x.fillRect(-22 + (y < -60 ? 2 : 0), y, 44 - (y < -60 ? 4 : 0), 24); R(-22, -182, 44, 12, NUIT); R(-13, -210, 26, 28, JAUNE); x.fillStyle = c; x.beginPath(); x.moveTo(-20, -210); x.lineTo(0, -236); x.lineTo(20, -210); x.fill(); x.restore(); };
/** Le ciel et l'horizon d'un pays ; `a` : l'intensité ; `ile` : la composition. */
function lumiere(p, t, a, ile) {
  const C = vives(p.c), f = lumiereDe(p.code), base = ile ? 470 : 1040, n = C.length, chaud = ['#FFCF2E', '#FFD91F', '#FFD02E', '#FFC61E', '#FFDA3C', '#FFCE2E', '#FDC22E'], c0 = C.find((c) => c !== B && !chaud.includes(c)) || C.find((c) => c !== B) || C[0], g0 = x.createLinearGradient(0, 0, 0, H); g0.addColorStop(0, rgba(c0, .42 * a)); g0.addColorStop(.55, rgba(c0, .10 * a)); g0.addColorStop(1, rgba(C[n - 1] === B ? c0 : C[n - 1], .34 * a)); x.fillStyle = g0; x.fillRect(0, 0, W, H);
  x.save(); x.globalCompositeOperation = 'lighter';
  if (f === 'aurore') for (let r = 0; r < 3; r++) { const c = C[r % n], q = c === B ? .3 : .55, g = x.createLinearGradient(0, 0, 0, 100); g.addColorStop(0, rgba(c, 0)); g.addColorStop(.14, rgba(c, q)); g.addColorStop(.4, rgba(c, q * .5)); g.addColorStop(1, rgba(c, 0)); x.fillStyle = g; for (let X = 0; X < W; X += 8) { const y = 50 + r * 46 + 60 * sin(X / 260 + t * .9 + r * 1.9) + 26 * sin(X / 97 - t * 1.3 + r), h = 360 + 130 * sin(X / 170 + t * 1.1 + r * 2.4); x.save(); x.globalAlpha = a * (.4 + .6 * sin(X / 71 + t * 1.7 + r * 3) ** 2); x.translate(X, y - 40); x.scale(1, h / 100); x.fillRect(0, 0, 8, 100); x.restore(); } }
  if (f === 'soleil') { const N = 28; for (let i = 0; i < N; i++) { const c = C[i % n]; faisceau(960, 540, i / N * TAU + t * .16, TAU / N * .36, 1250, c, (c === B ? .26 : .5) * a * (.72 + .28 * sin(t * 2.2 + i * 1.7))); } }
  if (f === 'phares') for (const [X, s] of [[ile ? 150 : 96, 1], [ile ? 1770 : 1824, -1]]) for (let i = 0; i < 3; i++) { const an = -PI / 2 + s * (.55 + .75 * sin(t * 1.15 + i * .55 + (s > 0 ? 0 : 1.1))) + (i - 1) * .34; faisceau(X, ile ? 128 : 640, an, .12, 1500, C[i % n], (C[i % n] === B ? .34 : .62) * a); }
  if (f === 'ville') for (let i = 0; i < 8; i++) { const X = 120 + i * 240, c = C[i % n]; faisceau(X, base, -PI / 2 + .5 * sin(t * 1.25 + i * 1.3), .075, 1150, c, (c === B ? .32 : .58) * a); }
  if (f === 'sommets') { const g = x.createRadialGradient(960, base - 120, 0, 960, base - 120, 1200); g.addColorStop(0, rgba('#FFE58A', .5 * a)); g.addColorStop(.4, rgba(c0, .42 * a)); g.addColorStop(1, rgba(c0, 0)); x.fillStyle = g; x.fillRect(0, 0, W, H); }
  x.restore();
  if (f === 'sommets') { for (let i = 0; i < 46; i++) rond(alea(i) * W, alea(i + 60) * base * .6, 2 + 3 * alea(i + 9) * (.5 + .5 * sin(t * 3 + i)), rgba(CREME, .8 * a)); const M = [[-60, 210, 330], [250, 70, 380], [560, 230, 300], [1330, 220, 310], [1650, 50, 390], [1980, 200, 330]], jour = lin(a, 0, 1); M.forEach(([X, y, l], i) => { const S = ile ? y : y + 330, D = [[X - l, base + 40], [X, S], [X + l, base + 40]]; x.fillStyle = i % 2 ? '#22367F' : '#1B2C6C'; x.beginPath(); D.forEach((q) => x.lineTo(...q)); x.fill(); x.save(); x.beginPath(); D.forEach((q) => x.lineTo(...q)); x.clip(); const b = S + (base - S) * .75 * jour, g = x.createLinearGradient(0, S, 0, b + 1); g.addColorStop(0, rgba(B, .95)); g.addColorStop(.45, rgba(c0, .8)); g.addColorStop(1, rgba(c0, 0)); x.fillStyle = g; x.beginPath(); x.moveTo(X, S); x.lineTo(X + l, base + 40); x.lineTo(X + l * .18, base + 40); x.closePath(); x.fill(); x.globalAlpha = .4; x.fillRect(X - l, S, 2 * l, b - S); x.restore(); }); }
  if (f === 'ville') for (let i = 0; i < 26; i++) { const l = 76, X = i * l - 20, h = 70 + 150 * alea(i * 3 + (p.i ?? 0)), y = base - h; R(X, y, l - 6, h + 60, i % 2 ? '#0F1B4D' : '#0B153F'); for (let k = 0; k < 12; k++) { const e = lin(a, alea(i * 13 + k) * .8, alea(i * 13 + k) * .8 + .2); if (alea(i * 7 + k * 5) > .35 && 18 + floor(k / 3) * 34 < h - 10) R(X + 11 + (k % 3) * 18, y + 16 + floor(k / 3) * 34, 11, 17, rgba(C[(i + k) % n], .95 * e * (.75 + .25 * sin(t * 2 + i + k)))); } }
  // la lumière tombe sur l'eau
  const y0 = ile ? 900 : 950; for (let i = 0; i < 84; i++) { const y = y0 + alea(i) * (H - y0), X = (alea(i + 200) * W + t * 40 * (alea(i + 5) - .3) + W) % W, e = .5 + .5 * sin(t * (2 + 2 * alea(i + 80)) + i * 2.1), c = C[i % n]; x.strokeStyle = rgba(c, .9 * a * e); x.lineWidth = 7; x.lineCap = 'round'; x.beginPath(); x.moveTo(X, y); x.lineTo(X + 30 + 80 * alea(i + 33), y); x.stroke(); }
}
/** Le courant éclairé : un halo dans ses couleurs, et une lueur à sa pointe. */
function courantVif(c, C, l, b, t, a) { const V = vives(C), v = V.find((k) => k !== B) || V[0]; x.save(); x.globalCompositeOperation = 'lighter'; const i1 = au(c, b * c.L).i; if (b > 0) for (const [e, o] of [[140, .036], [108, .044], [78, .056], [50, .07], [24, .09]]) { trait(c.p, 0, i1); x.lineCap = 'round'; x.lineJoin = 'round'; x.strokeStyle = rgba(v, o * a); x.lineWidth = l + e; x.stroke(); } x.restore(); courant(c, C, l, { b, t, v: 700, reflet: .5 }); if (b > 0 && b < 1) { const q = au(c, b * c.L), g = x.createRadialGradient(q.x, q.y, 0, q.x, q.y, 300); g.addColorStop(0, 'rgba(255,250,230,.75)'); g.addColorStop(.3, rgba(v, .45)); g.addColorStop(1, rgba(v, 0)); x.save(); x.globalCompositeOperation = 'lighter'; x.fillStyle = g; x.fillRect(q.x - 300, q.y - 300, 600, 600); x.restore(); } }
// l'île : le fleuve se sépare à gauche, passe au-dessus et en dessous, et se referme à droite
const LB = 128, bras = (s) => souple([[-200, 540 + s * 62], [40, 540 + s * 66], [260, 540 + s * 128], [560, 540 + s * 268], [960, 540 + s * 312], [1360, 540 + s * 268], [1660, 540 + s * 128], [1880, 540 + s * 66], [2120, 540 + s * 62]], 18), BRAS = [bras(-1), bras(1)];
const rivage = (m) => { const h = decale(BRAS[0], LB / 2 + m), b = decale(BRAS[1], -LB / 2 - m), dedans = ([X, y], s) => (y - 540) * s > 4 && X > 60 && X < 1860; return [...h.filter((q) => dedans(q, -1)), ...b.filter((q) => dedans(q, 1)).reverse()]; };
const ILE = [rivage(0), rivage(15), rivage(27)], tracer = (P) => { x.beginPath(); P.forEach((q) => x.lineTo(...q)); x.closePath(); };
const peuplier = (X, Y, h, c, t) => { x.save(); x.translate(X, Y); x.rotate(.02 * sin(t * 1.6 + X)); R(-4, -h * .25, 8, h * .25, '#6B4326'); x.fillStyle = c; x.beginPath(); x.ellipse(0, -h * .58, h * .15, h * .43, 0, 0, TAU); x.fill(); x.fillStyle = 'rgba(12,23,66,.28)'; x.beginPath(); x.ellipse(0, -h * .58, h * .15, h * .43, 0, -PI / 2, PI / 2); x.fill(); x.restore(); };
/** Une vieille maison du bord de l'eau : pierre en bas, étage à colombages en avant, toit de tuiles ; ses fenêtres s'allument aux couleurs du pays. */
const maison = (X, Y, l, h, k, C, a, t) => { const e = h * .46, o = l * .08, y = Y - h; R(X, Y - e, l, e, k % 2 ? '#E9C98A' : PIERRE); R(X - o, y, l + 2 * o, h - e, CREME); x.fillStyle = '#7A4A2B'; for (let i = 0; i <= 3; i++) x.fillRect(X - o + i * (l + 2 * o - 5) / 3, y, 5, h - e); x.fillRect(X - o, Y - e - 6, l + 2 * o, 6); x.fillRect(X - o, y + (h - e) * .5, l + 2 * o, 4); x.fillStyle = k % 3 ? '#D4602F' : '#B8492A'; x.beginPath(); x.moveTo(X - o - 9, y + 2); x.lineTo(X + l / 2, y - l * .42); x.lineTo(X + l + o + 9, y + 2); x.fill(); const c = C[k % C.length], v = .7 + .3 * sin(t * 2.4 + k * 1.9); for (const [f, g] of [[.2, .16], [.62, .16], [.2, .66], [.62, .66]]) { R(X + l * f, y + h * g, l * .2, h * .15, NUIT); R(X + l * f, y + h * g, l * .2, h * .15, rgba(c, a * v)); } };
const BOURG = [[418, 636, 50, 82], [476, 652, 56, 116], [540, 664, 52, 92]];
const MES = 1.697
/** Le défilé : `D.defile` : les pays de chaque voiture (un seul, ou trois au plus pour les grands pays) ; une mesure chacune. */
export function defile(t) {
  const V = D.defile ?? [], k = cl(floor(t / MES), 0, max(0, V.length - 1)), u = t - k * MES, der = k === V.length - 1, ids = V[k] ?? []
  if (!ids.length) return FOND()
  if (ids.length > 1) return groupe(t, u, ids.map((i) => PAYS[i]), der ? 0 : lin(u, MES - .22, MES))
  const d = MES, p = PAYS[ids[0]], avant = V[k - 1], av = avant?.length === 1 ? PAYS[avant[0]] : null, q = der ? 0 : lin(u, d - .22, d), a = pas(u, .05, .55) * (1 - (der ? 0 : pas(u, d - .24, d))), b = io(u, 0, .62), e = so(u, .22, .62), v = vives(p.c).find((c) => c !== B) || CREME, VC = vives(p.c)
  FOND(); lumiere(p, t, a, true); if (lumiereDe(p.code) === 'phares') { x.fillStyle = '#0F1B4D'; for (const X of [120, 1800]) { x.beginPath(); x.ellipse(X, 470, 330, 152, 0, PI, TAU); x.fill() } phare(150, 330, .92, v, 1); phare(1770, 330, .92, v, -1) }
  tracer(ILE[0]); x.fillStyle = PIERRE; x.fill(); tracer(ILE[1]); x.fillStyle = OMBRE; x.fill(); tracer(ILE[2]); x.fillStyle = '#101C52'; x.fill(); x.save(); tracer(ILE[2]); x.clip(); const g = x.createRadialGradient(960, 540, 120, 960, 540, 820); g.addColorStop(0, rgba(v, 0)); g.addColorStop(1, rgba(v, .55 * a)); x.fillStyle = g; x.fillRect(0, 0, W, H); x.restore()
  ;[0, 1].forEach((s) => { const mir = (X, l = 0) => s ? 1920 - X - l : X; peuplier(mir(356), 606, 118, '#2C9184', t); peuplier(mir(392), 616, 160, '#237A70', t); BOURG.forEach(([X, Y, l, h], j) => maison(mir(X, l), Y, l, h, j + s * 3, VC, a, t)) })
  { const X = 512, Y = 566; R(X - 17, Y - 40, 34, 58, '#E9C98A'); R(X - 17, Y - 40, 34, 7, OMBRE); x.fillStyle = '#8A3B24'; x.beginPath(); x.moveTo(X - 23, Y - 39); x.lineTo(X, Y - 92); x.lineTo(X + 23, Y - 39); x.fill(); R(X - 6, Y - 25, 12, 18, rgba(VC[0], .3 + .7 * a)) }
  ;[0, 1].forEach((i) => { const C = i ? [...p.c].reverse() : p.c; if (av) courant(BRAS[i], i ? [...av.c].reverse() : av.c, LB, { t }); courantVif(BRAS[i], C, LB, b, t, a) })
  x.save(); tracer(ILE[2]); x.clip(); x.globalAlpha = 1 - q; voile(p.code, 960, 448 + (1 - e) * 420, 190, t, { am: 9 }); x.restore(); T(p.nom, 960, 630, 98, { al: 'c', p: lin(u, .36, .62), q, max: 610 }); T([p.artiste, p.titre && `« ${p.titre} »`].filter(Boolean).join(', '), 960, 708, 38, { al: 'c', c: JAUNE, g: 600, p: lin(u, .48, .74), q, max: 640 })
}
function groupe(t, u, L, q) {
  FOND(); riviere(t, 950, 4, 42); const n = L.length; L.forEach((p, k) => { const X = 960 + (k - (n - 1) / 2) * 620 - 290, d = k * .12; courant(arche(X + 45, 490, 190, 928), p.c, 80, { b: io(u, d, d + .7), t }); x.save(); x.beginPath(); x.rect(X + 86, 380, 408, 330); x.clip(); x.translate((1 - so(u, d + .3, d + .7)) * -460, 0); voile(p.code, X + 290, 545, 262, t, { am: 10 }); x.restore(); T(p.nom, X + 290, 780, 64, { al: 'c', p: lin(u, d + .4, d + .7), q, max: 390 }); T(p.artiste, X + 290, 848, 32, { al: 'c', c: JAUNE, g: 600, p: lin(u, d + .5, d + .8), q, max: 380 }) }); T('Les grands pays', 960, 100, 92, { al: 'c' })
}
/** Tous les affluents, un seul fleuve ; puis tout le monde autour du titre (trois secondes dans l'hymne). */
export function ensemble(t0) {
  FOND(); const t = t0 * 2, n = GENS.length, h1 = Math.ceil(n / 2), pt = min(52, 440 / max(1, n)), cols = max(1, h1), ec = min(420, 1700 / cols), r = min(128, ec * .36)
  GENS.forEach((g, k) => { const haut = k < h1, j = haut ? k : n - 1 - k, m = haut ? h1 : n - h1, X = mix(1100, 180, m > 1 ? j / (m - 1) : .5), Y = haut ? -140 : H + 140, y = 540 + (k - (n - 1) / 2) * pt, c = coude([[X, Y], [X, y, 150], [W + 200, y]]), e = min(k, 7) * .1, b = io(t, .1 + e, 2.7 + e); courant(c, [g.c], pt - 2, { a: io(t, 2.6 + e * .6, 4 + e * .6), b, t, v: 600 }); if (b < 1) { const a = au(c, c.L * b); visage(k, a.x, a.y, 62, g.c, { an: 5 }) } })
  GENS.forEach((g, k) => { const haut = k < h1, j = haut ? k : k - h1, m = haut ? h1 : n - h1; visage(k, 960 + (j - (m - 1) / 2) * ec, haut ? 235 : 845, r, g.c, { p: bond(t, 3.4 + k * .8 / n, 4 + k * .8 / n), an: 9 }) })
  T('Tous ensemble', 960, 540, 210, { al: 'c', p: lin(t, 3.6, 4.4), max: 1760 })
}
/** Le fleuve au calme, sous un texte de l'ouverture. */
export function fond(t) { FOND(); riviere(t, 800, 6, 50) }

// le tracé des deux chiffres, dans le cadre de l'image : l'eau les découvre en suivant leur forme
const T1 = coude([[20, 270], [300, 70, 12], [300, 760]]), T2 = coude([[560, 330], [560, 90, 210], [980, 90, 230], [980, 330, 180], [560, 580, 14], [1140, 590]])
let toile = null
/** Le « 12 » : complet à 3,7 s, sur l'accord. */
export function douze(t) {
  FOND(); for (let i = 0; i < 9; i++) { const r = (t * 170 + i * 150) % 1350; x.strokeStyle = EAUX[i % 8]; x.globalAlpha = .34 * (1 - r / 1350) * pas(t, 2.6, 3.7); x.lineWidth = 34; x.beginPath(); x.arc(960, 470, r, 0, TAU); x.stroke() } x.globalAlpha = 1
  const a = io(t, .5, 1.9), b = io(t, 1.4, 3.7), im = IM.douze, e = (1.2 + .05 * bond(t, 3.6, 4.2)) * (1 + .010 * sin(t * 4.2) * pas(t, 4, 4.8))
  if (!im) { chiffre(1, 490, 120, 400, LOT, 180, { b: a, t }); chiffre(2, 1020, 130, 400, GARONNE, 180, { b, t }) } else {
    const g = (toile ??= Object.assign(document.createElement('canvas'), { width: 1100, height: 663 })).getContext('2d'); x.save(); x.translate(960, 440); x.scale(e, e); x.translate(-550, -331)
    if (b >= 1) x.drawImage(im, 0, 0, 1100, 663); else { g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, 1100, 663); for (const [c, p] of [[T1, a], [T2, b]]) if (p > 0) { const i1 = au(c, p * c.L).i; g.strokeStyle = '#fff'; g.lineWidth = c === T1 ? 300 : 260; g.lineCap = g.lineJoin = 'round'; g.beginPath(); for (let i = 0; i <= i1; i++) g.lineTo(...c.p[i]); g.stroke() } g.globalCompositeOperation = 'source-in'; g.drawImage(im, 0, 0, 1100, 663); x.drawImage(toile, 0, 0) }
    x.restore(); for (const [c, p, C] of [[T1, a, LOT], [T2, b, GARONNE]]) if (p > 0 && p < 1) { const q = au(c, p * c.L); for (let i = 0; i < 7; i++) { const n = (t * 2.4 + i / 7) % 1, A = q.a + PI + (i - 3) * .5; rond(960 + (q.x - 550) * e + cos(A) * n * 190, 440 + (q.y - 331) * e + sin(A) * n * 190, 17 * (1 - n), C[i % 4]) } }
  }
  T('12 points, la soirée', 960, 926, 76, { al: 'c', p: lin(t, 3.7, 4.2) })
}
/** Place à l'émission : les courants encadrent l'écran, et s'écartent à la dernière seconde. */
export function emission(t) {
  const s = D.direct?.reste?.() ?? 9, z = 1 - cl(s / 1.1); R(0, 0, W, H, '#05070f'); for (let i = 0; i < 8; i++) { const m = 16 + i * 30 - io(z, 0, 1) * 270, c = coude([[960, H - m], [m, H - m, 190 - i * 18], [m, m, 190 - i * 18], [W - m, m, 190 - i * 18], [W - m, H - m, 190 - i * 18], [959, H - m]]); courant(c, [EAUX[i]], 25, { b: io(t, i * .07, 1.9 + i * .07), t }) }
  const plex = !D.appli || D.appli === 'Plex', q = lin(z, .1, .5); T(plex ? 'Place à l’émission' : 'Place au direct', 960, 480, 118, { al: 'c', p: lin(t, .9, 1.4), q, max: 1300 }); T('On se retrouve pour les votes', 960, 604, 46, { al: 'c', c: JAUNE, g: 600, p: lin(t, 1.3, 1.8), q }); if (D.appli) T(`${D.appli} s’ouvre dans ${Math.ceil(s)} s`, 960, 690, 38, { al: 'c', g: 600, p: lin(t, 1.5, 2), q }); else if (D.consigne) T(D.consigne, 960, 690, 38, { al: 'c', g: 600, p: lin(t, 1.5, 2) })
}
/** Fin des votes : les votes coulent encore, l'écluse se ferme, et l'eau a tout rempli sur « now! ». */
export function stop(t0) {
  const t = t0 + 1.6, fond = t0 < 1.7 ? NUIT : null
    // Les votes coulent encore ; l'écluse se ferme.
    FOND(); const X = 690, f = lin(t, 2.2, 2.55), ch = t > 2.55 ? sin(t * 60) * 14 * Math.exp(-(t - 2.55) * 7) + sin(t * 34) * 1.6 * pas(t, 4, 6) : 0; x.save(); x.translate(0, ch);
    // l'eau n'a plus d'issue : elle s'accumule contre les portes, et les courants gonflent en remontant jusqu'à remplir l'écran
    const a = max(0, t - 2.5), coule = t < 2.5 ? t : 2.5 + (1 - Math.exp(-a * 1.6)) / 1.6;
    for (let i = 0; i < 8; i++) { const y = 135 + i * 116, plein = 67.5 + i * 135;
      if (t < 2.5) { courant(onde(-60, W + 60, y, t, 15, 420, i * .5), [EAUX[i]], 84, { b: so(t0, i * .05, .8 + i * .05), t: coule, v: 900 }); continue; }
      courant(onde(X, W + 60, y, t, 15, 420, i * .5), [EAUX[i]], 84, { a: so(a, i * .03, .7 + i * .04), b: 1, t: coule, v: 900 });
      const n = 34, g = (u) => pas(a, .1 + (1 - u) * 1.5, 1.7 + (1 - u) * 2.1), P = Array.from({ length: n + 1 }, (_, k) => { const u = k / n, X1 = u * (X + 60) - 60, w = g(u); return { X: X1, y: mix(y + 15 * sin(X1 / 420 * TAU * .5 + t * 1.5 + i * .5) + 6 * sin(X1 / 420 * 1.7 + t * .9), plein, w), l: mix(84, 137, w) + (1 - w) * w * 22 * sin(t * 6 + i) }; });
      const bord = (s) => P.map((p) => [p.X, p.y + s * p.l / 2 + 5 * g((p.X + 60) / (X + 60)) * sin(p.X / 120 + t * 1.8 + (i + (s > 0 ? 1 : 0)) * 1.3)]), ht = bord(-1), bs = bord(1); x.fillStyle = EAUX[i]; x.beginPath(); ht.forEach((p) => x.lineTo(...p)); bs.reverse().forEach((p) => x.lineTo(p[0], p[1] + 1.5)); x.fill();
      x.save(); x.strokeStyle = i === 4 ? '#9FB6E8' : '#FFFFFF'; x.globalAlpha = .34; x.lineWidth = 6; x.lineCap = 'round'; x.setLineDash([60, 230]); x.lineDashOffset = -(coule * 900 + i * 97); x.beginPath(); P.forEach((p) => x.lineTo(p.X, p.y)); x.stroke(); x.restore(); }
    const porte = (s) => { const Y = s < 0 ? mix(-560, 0, f * f) : mix(H + 20, 540, f * f); R(X - 40, Y, 96, 540, PIERRE); R(X - 40, Y, 14, 540, CREME); R(X + 44, Y, 12, 540, OMBRE); for (let i = 1; i < 6; i++) R(X - 26, Y + i * 90 - 6, 70, 8, OMBRE); }; porte(-1); porte(1); if (f >= 1) { R(X - 52, 520, 120, 40, LOT[2]); } x.restore();
    
    // les mots de la soirée : « Europe, » barré, « euh… le salon, stop voting now! »
    const l = T('Europe,', 850, 190, 120, { fond, p: lin(t0, .3, .6), c: t0 > 1.4 ? '#9FB6E8' : CREME }); if (t0 > 1.2) { x.strokeStyle = LOT[2]; x.lineWidth = 14; x.lineCap = 'round'; x.beginPath(); x.moveTo(836, 202); x.lineTo(836 + (l + 28) * pas(t0, 1.2, 1.5), 178); x.stroke(); } T('euh…', 870 + l, 190, 64, { fond, p: lin(t0, 1.4, 1.7), g: 600 }); T('le salon,', 850, 350, 150, { p: lin(t0, 1.95, 2.25), max: 980 }); T('stop voting', 850, 520, 150, { p: lin(t0, 3.4, 3.7), max: 980 }); T('now!', 850, 770, 330, { p: lin(t0, 4.8, 5.05), c: JAUNE, max: 980 }); T(D.avecJury ? 'Les votes sont clos. Place aux points du jury.' : 'Les votes sont clos. Place aux points.', 856, 985, 38, { g: 600, p: lin(t0, 5.8, 6.3), max: 980 });
}
export function rebours(t) {
    const k = min(5, floor(t)), u = t - k, n = 5 - k, C = [LOT, [LOT[1], LOT[2], LOT[3], LOT[0]], GARONNE, [GARONNE[1], GARONNE[2], GARONNE[3], GARONNE[0]], [LOT[3], LOT[2], LOT[1], LOT[0]], [CREME, JAUNE, LOT[1], LOT[2]]][k];
    FOND(); const m = (k + io(u, 0, .7)) / 6, y = H + 40 - m * 760; for (let i = 0; i < 9; i++) courant(onde(-60, W + 60, y + i * 100, t * 1.5, 16, 520, i * .4), [['#1E3178', '#223888'][i % 2]], 104, { t, b: 1, reflet: .16 });
    const e = 1.06 - .06 * so(u, 0, .4); x.save(); x.translate(960, 540); x.scale(e, e); chiffre(n, -260, -416, 520, C, 208, { a: k < 5 ? io(u, .72, 1.05) : 0, b: io(u, 0, .42), t, v: 1100 }); x.restore();
}
