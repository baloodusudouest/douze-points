// 1.51 : 2021 Rotterdam : chaque pays de la soirée est un éclat de papier à deux couleurs de son drapeau, posé dans la vraie direction de sa
// capitale vue de Rotterdam, et long comme sa distance. Ailleurs, les éclats se plient en un long ruban qui avance. Dessins originaux.
import { C, enVrai, PAYS } from '../habillage.js'
import { borne, couvrir, hasard, lisse, mele, monde, rgb, sort, T } from './commun.js'
import { vusDeRotterdam } from './capitales.js'

export function lignes(toile) {
  return monde(toile, ({ g, W, H, X, ici, ecrire, teinte, ombrer }) => {
    let cle = null, liste = []
    const pays = () => { const k = PAYS.join(); if (k !== cle) { cle = k; liste = vusDeRotterdam(PAYS) } return liste }
    const NUIT = [18, 9, 56]
    const violet = (h, force) => { const d = g.createRadialGradient(W * 0.5, H * 0.5, 0, W * 0.5, H * 0.5, W * 0.65); d.addColorStop(0, '#3a1f8e'); d.addColorStop(1, '#150a42'); g.globalAlpha = force; g.fillStyle = d; g.fillRect(0, 0, W, H); g.globalAlpha = 1 }
    const triangle = (a, b, c) => { const p = new Path2D(); p.moveTo(...a); p.lineTo(...b); p.lineTo(...c); p.closePath(); return p }, entre = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
    /** Une facette : sa couleur, et une fois sur trois un motif à l'intérieur (des ondes, des tiges). */
    function facette(p, c, a, motif, h, boite) {
      g.globalAlpha = a; g.fillStyle = rgb(c); g.fill(p)
      if (!motif) return
      g.save(); g.clip(p); g.strokeStyle = rgb(mele(c, motif === 1 ? [255, 255, 255] : [10, 5, 40], 0.34)); g.lineWidth = X(motif === 1 ? 5 : 7); g.beginPath(); const [x, y, l, b] = boite
      if (motif === 1) for (let j = 0; j * X(17) < b; j++) for (let q = 0; q <= 14; q++) { const u = x + (q / 14) * l, v = y + j * X(17) + X(6) * Math.sin(q * 1.1 + j * 0.8 + h); if (q) g.lineTo(u, v); else g.moveTo(u, v) }
      else for (let j = -4; j * X(38) < l + b; j++) { g.moveTo(x + j * X(38), y + b); g.lineTo(x + j * X(38) + b * 0.7, y) }
      g.stroke(); g.restore()
    }
    const boiteDe = (...P) => { const x = P.map((p) => p[0]), y = P.map((p) => p[1]), a = Math.min(...x), b = Math.min(...y); return [a, b, Math.max(...x) - a, Math.max(...y) - b] }
    /** La rose des pays. `ouv` : les éclats sortent du centre (0) jusqu'à leur ville (1). */
    function rose(ch, k, h, a, { ouv = 1, or = false, cx = W / 2, cy = H / 2, z = 1, de = 0.05, bat = 0 } = {}) {
      const l = pays(), n = l.length, larg = Math.min(9, 290 / n)
      l.forEach((p, i) => {
        const b = ((p.cap - 90 + 0.7 * Math.sin(h * 0.5 + i)) * Math.PI) / 180, loin = 0.34 + 0.72 * Math.min(1, Math.sqrt(p.km / 4200)), L = H * z * loin * (0.97 + 0.035 * Math.sin(h * 0.9 + i * 1.7) + bat * 0.12 * Math.sin(h * 7 + i)) * ouv, e = (larg * Math.PI) / 360
        // l'ellipse de l'écran : la direction reste vraie, la longueur s'étire vers les côtés
        const et = 1 + 0.42 * Math.cos(b) ** 2, P = (d, t) => [cx + Math.cos(b + t) * d, cy + Math.sin(b + t) * d], O = P(H * de, 0), A = P(L * et, -e), M = P(L * et * 1.02, 0), B = P(L * et, e)
        const vrai = or ? (f) => f() : enVrai, [c1, c2] = (or ? [C.or[0], i % 2 ? [255, 255, 255] : C.or[1]] : p.c).map((c) => (or ? c : teinte(ch, borne(M[0] / W), borne(M[1] / H), c)))
        vrai(() => { facette(triangle(O, A, M), c1, a, i % 3 === 0 ? 1 : 0, h, boiteDe(O, A, M)); facette(triangle(O, M, B), c2, a, i % 3 === 1 ? 2 : 0, h, boiteDe(O, M, B)) })
        // une lueur part de la ville et file vers Rotterdam
        const q = 1 - (((h * 0.32 + i * 0.37) % 1.5) / 1.1); if (q > 0 && q < 1) { g.globalAlpha = a * 0.85; g.fillStyle = '#ffffff'; g.fill((() => { const f = new Path2D(), u = Math.min(1, q + 0.07); f.moveTo(...entre(O, A, q)); f.lineTo(...entre(O, A, u)); f.lineTo(...entre(O, B, u)); f.lineTo(...entre(O, B, q)); f.closePath(); return f })()) }
      })
      g.globalAlpha = 1
    }
    /** Le ruban plié : des éclats bout à bout, pincés à chaque pli, aux couleurs des pays qui se suivent. */
    const r = hasard(21), plis = Array.from({ length: 24 }, () => [r(), r(), r()])
    function ruban(ch, h, a, { y = 0.88, ample = 0.09, large = 0.075, vite = 1, n = 9, or = false, decal = 0 } = {}) {
      const l = pays(), av = h * 0.16 * vite, j0 = Math.floor(av), f = av - j0, N = (j) => { const p = plis[(((j + decal) % 24) + 24) % 24]; return [((j - f - j0 + 0.0) / (n - 1)) * W * 1.12 - W * 0.06 + (p[0] - 0.5) * W * 0.05, H * (y + ample * ((j & 1 ? -1 : 1) * (0.45 + 0.55 * p[1]) + 0.12 * Math.sin(h * 0.8 + j)))] }
      for (let j = j0 - 1; j < j0 + n + 1; j++) {
        const A = N(j), B = N(j + 1), p = plis[(((j + decal) % 24) + 24) % 24], m = entre(A, B, 0.35 + 0.4 * p[2]), L = Math.hypot(B[0] - A[0], B[1] - A[1]) || 1, nx = (-(B[1] - A[1]) / L) * H * large * (0.7 + 0.7 * p[1]), ny = ((B[0] - A[0]) / L) * H * large * (0.7 + 0.7 * p[1])
        const k = (((j * 3 + decal) % l.length) + l.length) % l.length, c = or ? [C.or[0], [255, 255, 255], C.or[1], [255, 170, 40]] : [...l[k].c, ...l[(k + 1) % l.length].c].map((x) => teinte(ch, borne(m[0] / W), borne(m[1] / H), x)), haut = [m[0] + nx, m[1] + ny], cran = [m[0] + nx * 0.1, m[1] + ny * 0.1], bas = [m[0] - nx * 0.8, m[1] - ny * 0.8]
        ;(or ? (f) => f() : enVrai)(() => [[A, haut, cran], [haut, B, cran], [A, cran, bas], [cran, B, bas]].forEach((t, q) => facette(triangle(...t), q % 2 ? mele(c[q], [10, 5, 40], 0.16) : c[q], a, (j + q) % 5 === 0 ? 1 : (j + q) % 5 === 3 ? 2 : 0, h, boiteDe(...t))))
      }
      g.globalAlpha = 1
    }
    return {
      droit: true, ombre: NUIT,
      fond(ch, k, { force, vite, bas }) {
        const h = ch.h * (1 + vite * 2); violet(ch.h, force)
        if (bas) { ruban(ch, h, force, { y: 0.93, ample: 0.035, large: 0.045, n: 11 }); ombrer(k, 0.95, NUIT); return }
        rose(ch, k, h, force); ombrer(k, 0.97, NUIT)
      },
      // un drapeau plié : de grands éclats en éventail depuis un coin, chacun prend la lumière autrement
      matiere(image, h, x, y, l, b) {
        if (!image) return
        couvrir(g, image, x, y, l, b); g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip()
        const n = 6, bord = (j, v) => x + l * ((j + 0.32 * Math.sin(j * 2.3 + v * 2.6 + h * 0.5)) / n)
        for (let j = -1; j <= n; j++) {
          const A = [bord(j, 0), y], B = [bord(j + 1, 0), y], D = [bord(j, 1), y + b], E = [bord(j + 1, 1), y + b], s = Math.sin(j * 1.9 + h * 0.7)
          g.globalAlpha = 1; for (const [t, v] of [[triangle(A, B, D), s], [triangle(B, E, D), -s * 0.8]]) { g.fillStyle = v > 0 ? `rgba(255,255,255,${(0.06 + 0.15 * v).toFixed(3)})` : `rgba(18,9,56,${(0.05 - 0.26 * v).toFixed(3)})`; g.fill(t) }
          g.strokeStyle = 'rgba(255,255,255,.3)'; g.lineWidth = X(2); g.beginPath(); g.moveTo(...B); g.lineTo(...D); g.stroke()
        }
        g.restore()
      },
      fete(ch) { ruban(ch, ch.h * 2.4, 1, { y: 0.9, ample: 0.08, or: true }); ruban(ch, ch.h * 2.4 + 5, 1, { y: 0.09, ample: 0.07, or: true, decal: 7 }) },
      // à chaque seconde, les éclats jaillissent puis se replient sur le chiffre
      chiffre(ch, n, f) {
        violet(ch.h, 1); rose(ch, null, ch.h, 1, { ouv: 1.25 - 0.55 * lisse(f), cy: H * 0.52, z: 1.05 })
        const z = H * 0.33; g.fillStyle = '#150a42'; g.beginPath(); g.moveTo(W / 2 - z * 1.08, H * 0.52 - z * 0.94); g.lineTo(W / 2 + z * 0.96, H * 0.52 - z * 1.06); g.lineTo(W / 2 + z * 1.1, H * 0.52 + z * 0.96); g.lineTo(W / 2 - z * 0.94, H * 0.52 + z * 1.04); g.closePath(); g.fill()
        g.fillStyle = rgb(C.chiffre); ecrire(String(n), X(560), W / 2, H * 0.52, 1 + 0.1 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m) { const c = [[C.or[0], C.or[1]], [[255, 255, 255], [200, 190, 255]], [[255, 120, 100], [255, 190, 150]]][m]; for (let i = 0; i < 4; i++) { const u = x - l / 2 + (i / 4) * l, e = l / 4; g.fillStyle = rgb(c[i % 2]); g.fill(triangle([u, y], [u + e, y], [u + e * (i % 2 ? 0.25 : 0.7), y + X(58)])) } g.fillStyle = rgb(c[0]); g.fillRect(x - l / 2, y, l, X(9)) },
      // le passage : des éclats se déplient depuis le coin
      ouvrir(p) { const c = new Path2D(), n = 9, O = [-W * 0.04, H * 1.05]; for (let i = 0; i < n; i++) { const o = sort(p * 1.7 - 0.7 * (((i * 4) % n) / n)); if (o <= 0) continue; const a = -Math.PI / 2 - 0.06 + (i / n) * 1.72, b = -Math.PI / 2 - 0.06 + ((i + 1) / n) * 1.72, d = Math.hypot(W, H) * 1.2, m = a + (b - a) * Math.min(1, o * 1.02); c.moveTo(...O); c.lineTo(O[0] + Math.cos(a) * d, O[1] + Math.sin(a) * d); c.lineTo(O[0] + Math.cos(m + 0.002) * d, O[1] + Math.sin(m + 0.002) * d); c.closePath() } return c },
      front(p) { const l = pays(), n = 9, O = [-W * 0.04, H * 1.05]; for (let i = 0; i < n; i++) { const o = sort(p * 1.7 - 0.7 * (((i * 4) % n) / n)); if (o <= 0 || o >= 1) continue; const a = -Math.PI / 2 - 0.06 + (i / n) * 1.72, m = a + (1.72 / n) * Math.min(1, o * 1.02), d = Math.hypot(W, H) * 1.2, e = 0.045 * (1 - o), Q = (b) => [O[0] + Math.cos(b) * d, O[1] + Math.sin(b) * d]; const c = l[(i * 5) % l.length].c; g.fillStyle = rgb(c[0]); g.fill(triangle(O, Q(m), Q(m + e))); g.fillStyle = rgb(c[1]); g.fill(triangle(O, Q(m + e), Q(m + 2 * e))) } },
    }
  })
}
