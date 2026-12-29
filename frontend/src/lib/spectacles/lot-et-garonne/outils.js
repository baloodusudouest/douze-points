// « Lot-et-Garonne » (maquette du propriétaire, 29/12/2026) : les outils du dessin : chemins, courants, textes, pont, chiffres.
// Tout est à plat (canvas 2D, 1920 × 1080) et ne dépend que de l'heure donnée. Le contexte et la soirée sont posés par `poser` avant
// chaque image (dessin.js) : les modules les lisent ici.

export let x = null, D = null, PAYS = [], GENS = [], IM = { drapeaux: {}, portraits: [], photos: [], qr: null, douze: null };
export function poser(g, soiree = null) { x = g; if (soiree) ({ D, PAYS, GENS, IM } = soiree); }

export const W = 1920, H = 1080, PI = Math.PI, TAU = 2 * PI;
export const { sin, cos, abs, min, max, floor, hypot, pow, round, atan2, tan } = Math;
export const cl = (v, a = 0, b = 1) => max(a, min(b, v)), mix = (a, b, p) => a + (b - a) * p;
export const lin = (t, a, b) => cl((t - a) / (b - a));
export const pas = (t, a, b) => { const p = lin(t, a, b); return p * p * (3 - 2 * p); };
export const so = (t, a, b) => 1 - pow(1 - lin(t, a, b), 3);
export const io = (t, a, b) => { const p = lin(t, a, b); return p < .5 ? 4 * p * p * p : 1 - pow(-2 * p + 2, 3) / 2; };
export const bond = (t, a, b) => { const p = lin(t, a, b); return p >= 1 ? 1 : p <= 0 ? 0 : 1 + 2.2 * pow(p - 1, 3) + 1.2 * pow(p - 1, 2); };
export const alea = (i) => { const v = sin(i * 127.1 + 11.7) * 43758.5453; return v - floor(v); };

export const NUIT = '#14235C', NOIR = '#0C1742', PIERRE = '#F3D79B', OMBRE = '#D9A95B', CREME = '#FFF6DF', JAUNE = '#FFD15C';
export const LOT = ['#FFD15C', '#FF9F45', '#F4623A', '#D8455A'], GARONNE = ['#F7F3E3', '#9BE0CF', '#3FB6A8', '#3D86E8'], EAUX = [...LOT, ...GARONNE];




// ── Les chemins ───────────────────────────────────────────────────────────────────────────────────────────
/** Une ligne brisée dont chaque coin s'arrondit au rayon `r` (ou au 3e nombre du point). */
export function coude(P, r = 60) {
  const o = [[P[0][0], P[0][1]]], n = P.length;
  const droit = (b) => { const a = o[o.length - 1], d = hypot(b[0] - a[0], b[1] - a[1]), k = max(1, Math.ceil(d / 40)); for (let i = 1; i <= k; i++) o.push([mix(a[0], b[0], i / k), mix(a[1], b[1], i / k)]); };
  const lg = (a, b) => hypot(b[0] - a[0], b[1] - a[1]) || 1, U = P.slice(1).map((b, i) => [(b[0] - P[i][0]) / lg(P[i], b), (b[1] - P[i][1]) / lg(P[i], b)]);
  const F = P.map((_, i) => i && i < n - 1 ? atan2(abs(U[i - 1][0] * U[i][1] - U[i - 1][1] * U[i][0]), U[i - 1][0] * U[i][0] + U[i - 1][1] * U[i][1]) : 0), d = P.map((p, i) => F[i] > .01 ? (p[2] ?? r) * tan(F[i] / 2) : 0);
  for (let i = 0; i < n - 1; i++) { const l = lg(P[i], P[i + 1]), s = d[i] + d[i + 1]; if (s > l) { d[i] *= l / s; d[i + 1] *= l / s; } }      // deux coins trop proches se partagent la place
  for (let i = 1; i < n - 1; i++) {
    const B = P[i], u = U[i - 1], v = U[i], f = F[i]; if (f < .01 || d[i] < .5) { droit(B); continue; }
    const R = d[i] / tan(f / 2), s = u[0] * v[1] - u[1] * v[0] > 0 ? 1 : -1, S = [B[0] - u[0] * d[i], B[1] - u[1] * d[i]], c = [S[0] - s * u[1] * R, S[1] + s * u[0] * R], a0 = atan2(S[1] - c[1], S[0] - c[0]), k = max(6, Math.ceil(f * R / 14));
    droit(S); for (let j = 1; j <= k; j++) { const a = a0 + s * f * j / k; o.push([c[0] + R * cos(a), c[1] + R * sin(a)]); }
  }
  droit(P[n - 1]);
  return chemin(o);
}
/** Une courbe souple qui passe par tous les points. */
export function souple(P, n = 24) {
  const q = [P[0], ...P, P[P.length - 1]], o = [];
  for (let i = 1; i < q.length - 2; i++) for (let k = 0; k < n; k++) { const t = k / n, f = (m) => .5 * (2 * q[i][m] + (q[i + 1][m] - q[i - 1][m]) * t + (2 * q[i - 1][m] - 5 * q[i][m] + 4 * q[i + 1][m] - q[i + 2][m]) * t * t + (3 * q[i][m] - q[i - 1][m] - 3 * q[i + 1][m] + q[i + 2][m]) * t * t * t); o.push([f(0), f(1)]); }
  o.push(P[P.length - 1]); return chemin(o);
}
export function chemin(p) { const o = [p[0]]; for (const q of p) { const a = o[o.length - 1]; if (hypot(q[0] - a[0], q[1] - a[1]) > .01) o.push(q); } const l = [0]; for (let i = 1; i < o.length; i++) l.push(l[i - 1] + hypot(o[i][0] - o[i - 1][0], o[i][1] - o[i - 1][1])); return { p: o, l, L: l[l.length - 1] }; }
/** Le même chemin, décalé de `d` sur sa droite. */
export const decale = (c, d) => c.p.map((q, i) => { const a = c.p[max(0, i - 1)], b = c.p[min(c.p.length - 1, i + 1)], X = b[0] - a[0], Y = b[1] - a[1], l = hypot(X, Y) || 1; return [q[0] - Y / l * d, q[1] + X / l * d]; });
/** Le point du chemin à la distance `d`, avec sa direction. */
export function au(c, d) { d = cl(d, 0, c.L); let a = 0, b = c.l.length - 1; while (b - a > 1) { const m = (a + b) >> 1; c.l[m] <= d ? a = m : b = m; } const f = (d - c.l[a]) / ((c.l[b] - c.l[a]) || 1), A = c.p[a], B = c.p[b]; return { x: mix(A[0], B[0], f), y: mix(A[1], B[1], f), a: atan2(B[1] - A[1], B[0] - A[0]), i: a + f }; }
export function trait(q, i0, i1) { const pt = (i) => { const a = floor(i), b = min(q.length - 1, a + 1), f = i - a; return [mix(q[a][0], q[b][0], f), mix(q[a][1], q[b][1], f)]; }; x.beginPath(); x.moveTo(...pt(i0)); for (let i = floor(i0) + 1; i < i1; i++) x.lineTo(q[i][0], q[i][1]); x.lineTo(...pt(i1)); }
/** Un courant : `C` ses couleurs, `l` sa largeur, de `a` à `b` (0 à 1 du chemin) ; `t` fait couler ses reflets. */
export function courant(c, C, l, { a = 0, b = 1, t = null, bout = b < 1 || a > 0, v = 420, reflet = .34 } = {}) {
  if (b <= a || c.L < 2) return;
  const n = C.length, w = l / n; x.lineJoin = 'round';
  C.forEach((k, j) => {
    const q = decale(c, (j - (n - 1) / 2) * w), r = bout ? abs(j - (n - 1) / 2) * w * .5 / c.L : 0, A = a > 0 ? min(b, a + r) : 0, B = b < 1 ? max(A, b - r) : 1; if (B <= A) return;
    trait(q, au(c, A * c.L).i, au(c, B * c.L).i); x.lineCap = bout ? 'round' : 'butt'; x.lineWidth = w + (n > 1 ? .9 : 0); x.strokeStyle = k; x.stroke();
    if (t !== null) { x.save(); x.lineCap = 'round'; x.lineWidth = max(2, min(6, w * .13)); x.globalAlpha *= reflet; x.strokeStyle = k === '#FFFFFF' || k === CREME || k === GARONNE[0] ? '#9FB6E8' : '#FFFFFF'; x.setLineDash([46 + 22 * (j % 3), 210 + 60 * (j % 2)]); x.lineDashOffset = -(t * v + j * 97); x.stroke(); x.restore(); }
  });
}
/** Une onde posée : `n` rubans qui ondulent d'un bord à l'autre. */
export function onde(X0, X1, y, t, am = 12, lg = 260, ph = 0) { const p = []; for (let X = X0; X <= X1 + 1; X += 24) p.push([X, y + am * sin(X / lg * TAU * .5 + t * 1.5 + ph) + am * .4 * sin(X / lg * 1.7 + t * .9)]); return chemin(p); }

// ── Les textes ────────────────────────────────────────────────────────────────────────────────────────────
export const police = (px, f, g) => f === 'n' ? `800 condensed ${px}px "Bricolage Grotesque Variable", Syne, sans-serif` : `${g} ${px}px Syne, sans-serif`;
/** Un texte ; `p` : son entrée (0 à 1, il monte de derrière une ligne), `q` : sa sortie ; `al` : g, c, d ; `f` 'n' : les chiffres. */
export function T(s, X, Y, px, { al = 'g', c = CREME, f = '', g = 800, p = 1, q = 0, max: m = 9999, fond = null } = {}) {
  s = String(s); if (p <= 0 || q >= 1 || !s) return 0;
  x.save(); x.font = police(px, f, g); let w = x.measureText(s).width; if (w > m) { px *= m / w; x.font = police(px, f, g); w = m; }
  const X0 = X - (al === 'c' ? w / 2 : al === 'd' ? w : 0); x.textBaseline = 'middle'; x.textAlign = 'left';
  if (fond) { x.fillStyle = fond; x.globalAlpha *= min(p, 1 - q); x.fillRect(X0 - px * .3, Y - px * .62, w + px * .6, px * 1.24); }
  if (p < 1 || q > 0) { x.beginPath(); x.rect(X0 - 40, Y - px * .72, w + 80, px * 1.5); x.clip(); Y += (1 - (1 - pow(1 - cl(p), 3))) * px * 1.5 - pow(cl(q), 3) * px * 1.5; }
  x.fillStyle = c; x.fillText(s, X0, Y + (f === 'n' ? px * .03 : px * .04)); x.restore(); return w;
}
export const R = (X, Y, l, h, c) => { x.fillStyle = c; x.fillRect(X, Y, l, h); };
export const rond = (X, Y, r, c) => { x.fillStyle = c; x.beginPath(); x.arc(X, Y, max(0, r), 0, TAU); x.fill(); };
export function boite(X, Y, l, h, r, c) { x.fillStyle = c; x.beginPath(); x.roundRect(X, Y, l, h, r); x.fill(); }
/** Une image qui couvre un rectangle ; `v` : la part du haut gardée. */
export function couvrir(i, X, Y, l, h, v = .35) { const iw = i.naturalWidth || i.width, ih = i.naturalHeight || i.height, e = max(l / iw, h / ih); x.drawImage(i, X + (l - iw * e) / 2, Y + (h - ih * e) * v, iw * e, ih * e); }
/** Le visage de l'invité `k` dans son rond, cerclé de sa couleur ; sans photo : son initiale. */
export function visage(k, X, Y, r, c, { p = 1, an = 7 } = {}) { if (p <= 0) return; r *= p; rond(X, Y, r + an * 2, c); rond(X, Y, r + an, NUIT); const i = IM.portraits[k]; x.save(); x.beginPath(); x.arc(X, Y, max(1, r), 0, TAU); x.clip(); if (i) couvrir(i, X - r, Y - r, 2 * r, 2 * r); else { x.fillStyle = c === NUIT ? GENS[k].c : c; x.fillRect(X - r, Y - r, 2 * r, 2 * r); T((GENS[k].nom || '?').slice(0, 1).toUpperCase(), X, Y, r * 1.15, { al: 'c', c: NUIT }); } x.restore(); }
export const drapeau = (c, X, Y, h, a = 1) => { if (a <= 0 || !IM.drapeaux[c]) return; x.save(); x.globalAlpha *= a; const l = h * 4 / 3; x.fillStyle = CREME; x.fillRect(X - l / 2 - 2, Y - h / 2 - 2, l + 4, h + 4); x.drawImage(IM.drapeaux[c], X - l / 2, Y - h / 2, l, h); x.restore(); };
/** Le drapeau en tissu, porté par l'eau : `p` : ce qui est déjà déroulé. Dessiné à part, colonne par colonne sur des pixels entiers : aucune rayure. */
export const TISSU = document.createElement('canvas');
export function voile(c, X, Y, h, t, { p = 1, am = 16 } = {}) {
  const l = round(h * 4 / 3), n = 4, m = Math.ceil(am + 8), i = IM.drapeaux[c], g = TISSU.getContext('2d'); if (!i) return; TISSU.width = l; TISSU.height = Math.ceil(h + 2 * m);
  for (let u = 0; u < l * p; u += n) { const v = u / l, w = (am * v + 3) * sin(v * 7 - t * 4.2), b = min(n, l - u); g.drawImage(i, u / l * i.width, 0, b / l * i.width, i.height, u, m + w, b, h); }
  g.globalCompositeOperation = 'source-atop'; const d = g.createLinearGradient(0, 0, l, 0); for (let k = 0; k <= 24; k++) { const v = k / 24, o = cos(v * 7 - t * 4.2), f = .3 + v; d.addColorStop(v, o > 0 ? `rgba(255,255,255,${(o * .17 * f).toFixed(3)})` : `rgba(10,18,60,${(-o * .26 * f).toFixed(3)})`); } g.fillStyle = d; g.fillRect(0, 0, l, TISSU.height);
  x.drawImage(TISSU, X - l / 2, Y - h / 2 - m);
}

// ── Le pont ───────────────────────────────────────────────────────────────────────────────────────────────
export const NA = 23, PA = W / NA;
/** Les 23 arches. `ouvre(i)` : 0 à 1, l'arche se creuse ; `y` : le haut du tablier ; `h` : la hauteur sous le tablier. */
export function pont(y, h, t, { ouvre = () => 1, x0 = 0, n = NA, p = PA, tablier = 1, l = 54, fond = NUIT } = {}) {
  x.save(); if (tablier < 1) { x.beginPath(); x.rect(0, 0, W * tablier, H); x.clip(); }
  R(x0, y, n * p, h, PIERRE); R(x0, y, n * p, 18, '#3FB6A8'); R(x0, y + 18, n * p, 8, CREME); R(x0, y + 36, n * p, 6, OMBRE);
  x.save(); x.strokeStyle = '#D6F5EC'; x.globalAlpha = .8; x.lineWidth = 4; x.lineCap = 'round'; x.setLineDash([60, 170]); x.lineDashOffset = -t * 120; x.beginPath(); x.moveTo(x0, y + 9); x.lineTo(x0 + n * p, y + 9); x.stroke(); x.restore();
  for (let i = 0; i < n; i++) { const o = cl(ouvre(i)), X = x0 + p * (i + .5), H0 = (h - 52) * o; if (o <= 0) continue; x.fillStyle = fond; x.beginPath(); const r = min(l / 2, H0); x.moveTo(X - l / 2, y + h + 1); x.lineTo(X - l / 2, y + h - H0 + r); x.ellipse(X, y + h - H0 + r, l / 2, r, 0, PI, TAU); x.lineTo(X + l / 2, y + h + 1); x.fill(); }
  x.restore();
}
/** La péniche qui passe sur le canal, au-dessus de la rivière. */
export function peniche(X, y, c = '#E8442E') { x.save(); x.translate(X, y); x.fillStyle = c; x.beginPath(); x.moveTo(-95, -30); x.lineTo(95, -30); x.quadraticCurveTo(92, 6, 66, 8); x.lineTo(-80, 8); x.quadraticCurveTo(-96, 0, -95, -30); x.fill(); R(-95, -36, 190, 8, CREME); boite(-66, -62, 78, 27, [8, 8, 0, 0], CREME); for (let i = 0; i < 3; i++) rond(-48 + i * 21, -48, 6, NUIT); R(38, -82, 5, 48, CREME); x.fillStyle = JAUNE; x.beginPath(); x.moveTo(43, -82); x.lineTo(74, -71); x.lineTo(43, -60); x.fill(); x.restore(); }

/** Le chemin d'une grande arche où le courant entre à gauche, monte, passe et ressort à droite. */
export const grandeArche = (cx, r, haut, sol, bas = 170) => coude([[-140, sol], [cx - r, sol, bas], [cx - r, haut, r], [cx + r, haut, r], [cx + r, sol, bas], [W + 140, sol]]);
/** Une seule arche posée au sol. */
export const arche = (X, l, haut, sol) => coude([[X, sol], [X, haut, l / 2], [X + l, haut, l / 2], [X + l, sol]]);
/** Des voussoirs : les joints de pierre d'un arc de cercle. */
export function voussoirs(cx, cy, r0, r1, n, p = 1, c = NUIT, l = 6) { x.strokeStyle = c; x.lineWidth = l; x.lineCap = 'butt'; for (let i = 1; i < n; i++) { const a = PI + PI * i / n, u = so(p * n * .5 + .5 - abs(i - n / 2) * .5, 0, 3); if (u <= 0) continue; x.beginPath(); x.moveTo(cx + r0 * cos(a), cy + r0 * sin(a)); x.lineTo(cx + mix(r0, r1, u) * cos(a), cy + mix(r0, r1, u) * sin(a)); x.stroke(); } }
/** La pluie de fête : de petits courants qui tombent. */
export function fete(t, C, n = 120) { if (t <= 0) return; x.lineCap = 'round'; for (let i = 0; i < n; i++) { const d = alea(i) * 2.2, a = t - d; if (a < 0) continue; const v = 170 + alea(i + 300) * 210, y = -60 + (a * v) % (H + 160), X = alea(i + 77) * W + sin(a * 1.6 + i) * 40; x.strokeStyle = C[i % C.length]; x.lineWidth = 9 + alea(i + 9) * 8; x.beginPath(); x.moveTo(X, y); x.quadraticCurveTo(X + 22 * sin(a * 4 + i), y + 20, X + 6 * sin(a * 3), y + 42); x.stroke(); } }

// ── Les chiffres, écrits par un courant ───────────────────────────────────────────────────────────────────
export const CHIFFRES = {
  0: [[[.5, 0], [1, 0, .5], [1, 1.6, .5], [0, 1.6, .5], [0, 0, .5], [.52, 0]]],
  1: [[[.08, .42], [.52, 0, .25], [.52, 1.7]]],
  2: [[[0, .5], [0, 0, .5], [1, 0, .5], [1, .85, .42], [0, 1.6, .24], [1.08, 1.6]]],
  3: [[[.04, 0], [.95, 0, .4], [.95, .74, .4], [.36, .74]], [[.36, .74], [1, .74, .43], [1, 1.6, .43], [0, 1.6]]],
  4: [[[.8, .42], [.8, 1.7]], [[.12, 0], [.12, 1.08, .24], [1.14, 1.08]]],
  5: [[[.95, 0], [.1, 0, .22], [.1, .66, .22], [1, .66, .47], [1, 1.6, .47], [0, 1.6]]],
};
export function chiffre(k, X, Y, e, C, l, o = {}) { for (const P of CHIFFRES[k]) courant(coude(P.map(([a, b, r]) => [X + a * e, Y + b * e, (r ?? 0) * e])), C, l, o); }
/** Un passage : des courants traversent l'écran, `p` de 0 (rien) à 1 (couvert) à 2 (repartis). */
export function passage(p) { const n = 9, h = H / n; for (let i = 0; i < n; i++) { const d = abs(i - 4) * .06, a = io(p, d, 1 - .24 + d), b = io(p, 1 + d, 2 - .24 + d); if (a <= 0 || b >= 1) continue; const X0 = mix(-h, W + h, b), X1 = mix(-h, W + h, a); boite(X0 - h / 2, i * h - .5, X1 - X0 + h, h + 1, h / 2, EAUX[(i * 3) % 8]); } }
