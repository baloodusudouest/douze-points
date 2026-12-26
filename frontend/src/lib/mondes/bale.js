// 1.51 : 2025 Bâle : de grandes nappes de couleur vive, comme une soie, qui glissent l'une sur l'autre ; leurs bords se défont en trame
// d'imprimerie (des croix). Du vert acide, du magenta, du turquoise, de l'orange, du rouge, et du noir. Dessins originaux.
import { C } from '../habillage.js'
import { borne, couvrir, lisse, monde, nouvelle, rgb, sort } from './commun.js'

export function trame(toile) {
  return monde(toile, ({ g, W, H, X, ecrire, teinte, ombrer }) => {
    const ORANGE = [255, 128, 12], ROUGE = [250, 10, 24], TURQUOISE = [14, 220, 214], MAGENTA = [255, 68, 230], VERT = [46, 255, 122], NOIR = [8, 8, 8], BLANC = [255, 255, 255]
    // la trame : des croix en quinconce, fixes sur l'écran ; un motif à remplir, par taille de croix et par couleur
    const motifs = new Map(), Z = Math.max(4, Math.round(X(17)))
    function croix(c, plein) {
      const cle = `${c.map((x) => x >> 3)}|${plein}`; if (motifs.has(cle)) return motifs.get(cle)
      if (motifs.size > 500) motifs.clear()
      const [t, k] = nouvelle(Z * 2, Z * 2), b = Z * plein * 0.62, e = b * 0.46; k.fillStyle = rgb(c)
      for (const [x, y] of [[Z / 2, Z / 2], [Z * 1.5, Z * 1.5], [Z * 1.5, Z / 2], [Z / 2, Z * 1.5]]) { k.fillRect(x - b, y - e, 2 * b, 2 * e); k.fillRect(x - e, y - b, 2 * e, 2 * b) }
      const m = g.createPattern(t, 'repeat'); motifs.set(cle, m); return m
    }
    const GRADES = [0.9, 0.78, 0.65, 0.52, 0.39, 0.26, 0.15], N = 40
    /** Une nappe : pleine d'un côté de la courbe `f(u)` (en pixels), défaite en trame sur `large` de l'autre. `axe` : 'bas', 'haut', 'gauche',
     * 'droite' : le côté qu'elle remplit. */
    function nappe(f, c, axe = 'bas', large = 190, a = 1) {
      const deb = axe === 'bas' || axe === 'droite', cote = axe === 'bas' || axe === 'haut', L = cote ? W : H, fin = cote ? H : W, s = deb ? -1 : 1, e = X(large) / GRADES.length
      const P = (p, u, v) => (cote ? p.lineTo(u * L, v) : p.lineTo(v, u * L)), c2 = c.map(Math.round), vals = Array.from({ length: N + 1 }, (_, q) => f(q / N))
      g.globalAlpha = a; g.fillStyle = rgb(c2); const p = new Path2D(); vals.forEach((v, q) => P(p, q / N, v)); P(p, 1, deb ? fin + 4 : -4); P(p, 0, deb ? fin + 4 : -4); p.closePath(); g.fill(p)
      GRADES.forEach((t, i) => { const b = new Path2D(); vals.forEach((v, q) => P(b, q / N, v + s * e * i)); for (let q = N; q >= 0; q--) P(b, q / N, vals[q] + s * e * (i + 1)); b.closePath(); g.fillStyle = croix(c2, t); g.fill(b) })
      g.globalAlpha = 1
    }
    const onde = (h, p, a = 1) => (u) => a * (0.55 * Math.sin(u * 3.4 + h * 0.42 + p) + 0.3 * Math.sin(u * 6.1 - h * 0.31 + p * 2) + 0.15 * Math.sin(u * 10 + h * 0.6 + p))
    /** La soie : des nappes qui montent d'en bas et descendent d'en haut, chacune un pli plus loin que l'autre. */
    function soie(ch, h, force, { coul = [MAGENTA, ROUGE, ORANGE, TURQUOISE, VERT, [20, 120, 255]], haut = true, bas = 0.76, amp = 0.15, teinter = true } = {}) {
      const t = (u, v, c) => (teinter ? teinte(ch, u, v, c) : c)
      ;[0, 1, 2].forEach((i) => { const o = onde(h * (1 + i * 0.12), i * 1.3); nappe((u) => H * (bas + i * 0.115 + amp * o(u)), t(0.2 + i * 0.3, 0.9, coul[i]), 'bas', 200 - i * 40, force) })
      if (haut) [0, 1, 2].forEach((i) => { const o = onde(h * (1 + i * 0.12) + 20, 2 + i * 1.3); nappe((u) => H * (0.23 - i * 0.105 + amp * o(u)), t(0.8 - i * 0.3, 0.1, coul[3 + i]), 'haut', 200 - i * 40, force) })
    }
    return {
      droit: true, ombre: NOIR,
      fond(ch, k, { force, vite, bas }) { soie(ch, ch.h * (1 + vite * 2), force, bas ? { haut: false, bas: 0.86, amp: 0.07 } : {}); ombrer(k, 0.98, NOIR) },
      vif(ch, k) { g.fillStyle = rgb(C.vif.nuit); g.fillRect(0, 0, W, H); soie(ch, ch.h * 1.4, 1, { coul: [TURQUOISE, [20, 120, 255], MAGENTA, TURQUOISE, MAGENTA, ORANGE], teinter: false, bas: 0.8, amp: 0.13 }); ombrer(k, 1, C.vif.nuit) },
      // un drapeau de soie : des plis d'ombre et de lumière le traversent, leurs bords en trame
      matiere(image, h, x, y, l, b) {
        if (!image) return
        g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip(); couvrir(g, image, x, y, l, b)
        for (let i = 0; i < 6; i++) {
          const o = onde(h * 1.5 + i * 3, i * 1.7), v = ((i / 6 + h * 0.05) % 1) * 1.4 - 0.2, f = (u) => W * (v + 0.09 * o(u)), sombre = i % 2, c = sombre ? NOIR : BLANC, e = X(130) / GRADES.length
          const bande = (a, z) => { const p = new Path2D(); for (let q = 0; q <= N; q++) p.lineTo(f(q / N) + a, (q / N) * H); for (let q = N; q >= 0; q--) p.lineTo(f(q / N) + z, (q / N) * H); p.closePath(); return p }
          g.globalAlpha = sombre ? 0.24 : 0.26; g.fillStyle = rgb(c); g.fill(bande(0, X(46))); GRADES.forEach((t, j) => { g.fillStyle = croix(c, t); g.fill(bande(-e * (j + 1), -e * j)) }); g.globalAlpha = 1
        }
        g.restore()
      },
      fete(ch) { const h = ch.h * 2.2; nappe((u) => H * (0.8 + 0.12 * onde(h, 0)(u)), C.or[0], 'bas', 230, 1); nappe((u) => H * (0.92 + 0.08 * onde(h, 2)(u)), BLANC, 'bas', 110, 1); nappe((u) => H * (0.13 + 0.1 * onde(h + 9, 1)(u)), C.or[0], 'haut', 230, 1) },
      // la couleur se renverse à chaque seconde, une nappe noire monte dans le chiffre
      chiffre(ch, n, f) {
        const P = [[MAGENTA, ROUGE], [TURQUOISE, VERT], [VERT, TURQUOISE], [ORANGE, ROUGE], [MAGENTA, [20, 120, 255]], [VERT, ORANGE]], [c, d] = P[n], h = ch.h * 2
        g.fillStyle = rgb(c); g.fillRect(0, 0, W, H); nappe((u) => H * (1.02 - 0.42 * sort(f) + 0.12 * onde(h, n)(u)), d, 'bas', 260); nappe((u) => H * (-0.06 + 0.2 * sort(f) + 0.1 * onde(h, n + 3)(u)), d, 'haut', 220)
        g.fillStyle = rgb(NOIR); ecrire(String(n), X(960), W / 2, H * 0.52, 1 + 0.08 * (1 - sort(f / 0.2)))
      },
      sommet(x, y, l, h, m) { g.fillStyle = croix([VERT, MAGENTA, TURQUOISE][m], 0.78); g.fillRect(x - l / 2, y, l, X(52)); g.fillStyle = rgb([VERT, MAGENTA, TURQUOISE][m]); g.fillRect(x - l / 2, y, l, X(16)) },
      // le passage : une nappe traverse l'écran de gauche à droite
      ouvrir(p) { const c = new Path2D(), o = onde(p * 6, 1), x = (u) => W * (-0.2 + 1.4 * lisse(p) + 0.1 * o(u)); c.moveTo(-W, 0); for (let q = 0; q <= N; q++) c.lineTo(x(q / N), (q / N) * H); c.lineTo(-W, H); c.closePath(); return c },
      front(p) {
        const o = onde(p * 6, 1), x = (u) => W * (-0.2 + 1.4 * lisse(p) + 0.1 * o(u)), bande = (a, b, c) => { const q = new Path2D(); for (let i = 0; i <= N; i++) q.lineTo(x(i / N) + X(a), (i / N) * H); for (let i = N; i >= 0; i--) q.lineTo(x(i / N) + X(b) + X(30) * Math.sin((i / N) * 7 + p * 5), (i / N) * H); q.closePath(); g.fillStyle = c; g.fill(q) }
        bande(-4, 130, rgb(MAGENTA)); bande(126, 210, rgb(VERT)); GRADES.forEach((t, i) => bande(200 + i * 26, 230 + i * 26, croix(VERT, t)))
      },
    }
  })
}
