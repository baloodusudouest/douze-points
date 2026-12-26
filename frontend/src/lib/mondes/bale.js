// 1.51 : 2025 Bâle : un tunnel de cadres avance vers nous, en croix de trame géantes ; des couleurs qui se renversent.
import { C } from '../habillage.js'
import { borne, couvrir, lisse, monde, nouvelle, rgb, sort } from './commun.js'

export function trame(toile) {
  return monde(toile, ({ g, W, H, X, ecrire, teinte, ombrer }) => {
    const ORANGE = [255, 122, 20], ROUGE = [240, 20, 30], TURQUOISE = [18, 207, 208], ROSE = [255, 79, 160], NOIR = [10, 10, 10], BLANC = [255, 255, 255]
    // la trame : des croix en quinconce ; un motif à remplir, par taille de croix et par couleur
    const motifs = new Map()
    function croix(c, plein, pas = 24) {
      const cle = `${c.map((x) => x >> 3)}|${plein}|${pas}`; if (motifs.has(cle)) return motifs.get(cle)
      if (motifs.size > 400) motifs.clear()
      const z = Math.max(4, Math.round(X(pas))), [t, k] = nouvelle(z * 2, z * 2), b = z * plein * 0.5, e = b * 0.42; k.fillStyle = rgb(c)
      for (const [x, y] of [[z / 2, z / 2], [z * 1.5, z * 1.5]]) { k.fillRect(x - b, y - e, 2 * b, 2 * e); k.fillRect(x - e, y - b, 2 * e, 2 * b) }
      const m = g.createPattern(t, 'repeat'); motifs.set(cle, m); return m
    }
    const cadre = (p, cx, cy, l, h) => { p.rect(cx - l / 2, cy - h / 2, l, h) }
    /** Le tunnel : chaque cadre naît au centre et grandit en venant vers nous ; un sur deux en trame. */
    function tunnel(ch, h, force, { cx = W / 2, cy = H / 2, de = 0.1, n = 11, teintes = [ORANGE, ROUGE, TURQUOISE, ROSE], teinter = true, plein = false } = {}) {
      const av = (h * 0.32) % 1, tour = Math.floor(h * 0.32), taille = (i) => de * (1.36 ** (i + av)) * 1.0
      for (let i = n; i >= 0; i--) {
        const a = taille(i), b = taille(i + 1); if (a > 1.35) continue
        const j = i - tour, c0 = teintes[(((j >> 1) % teintes.length) + teintes.length) % teintes.length], c = teinter ? teinte(ch, borne(0.5 + a * 0.45), borne(0.5 - a * 0.4), c0) : c0, p = new Path2D()
        const net = ((j % 2) + 2) % 2, z = net && !plein ? a * 1.07 : b                 // au sombre : de fins cadres de lumière entre les trames
        cadre(p, cx, cy, W * z, H * z); cadre(p, cx, cy, W * a, H * a)
        g.globalAlpha = force * borne(a * 3)
        if (net) { g.fillStyle = rgb(c); g.fill(p, 'evenodd') } else { g.fillStyle = croix(c.map(Math.round), 0.82, 30); g.fill(p, 'evenodd') }
      }
      g.globalAlpha = 1
    }
    return {
      droit: true, ombre: NOIR,
      fond(ch, k, { force, vite, bas }) { tunnel(ch, ch.h * (1 + vite), force * (bas ? 0.55 : 1), bas ? { cy: H * 1.02, cx: W / 2 } : {}); ombrer(k, 0.975, NOIR) },
      vif(ch, k) { g.fillStyle = rgb(C.vif.nuit); g.fillRect(0, 0, W, H); tunnel(ch, ch.h, 1, { teintes: [ORANGE, TURQUOISE, ROUGE, ROSE], teinter: false, plein: true }); ombrer(k, 1, C.vif.nuit) },
      // un drapeau pris dans le tunnel : des cadres emboîtés qui avancent, leurs bords en croix
      matiere(image, h, x, y, l, b) {
        if (!image) return
        couvrir(g, image, x, y, l, b); g.save(); g.beginPath(); g.rect(x, y, l, b); g.clip()
        const cx = x + l / 2, cy = y + b / 2, av = (h * 0.4) % 1, j0 = Math.floor(h * 0.4)
        for (let i = 6; i >= 0; i--) {
          const a = 0.16 * 1.42 ** (i + av), c = 0.16 * 1.42 ** (i + 1 + av), z = 1.07, p = new Path2D(); if (a > 1) continue
          cadre(p, cx, cy, l * c, b * c); cadre(p, cx, cy, l * a, b * a)
          if ((((i - j0) % 2) + 2) % 2) { g.save(); g.clip(p, 'evenodd'); couvrir(g, image, cx - (l * z) / 2, cy - (b * z) / 2, l * z, b * z); g.restore() } else { g.globalAlpha = 0.2; g.fillStyle = croix(NOIR, 0.7, 22); g.fill(p, 'evenodd'); g.globalAlpha = 1 }
        }
        g.restore()
      },
      fete(ch) { g.save(); g.globalAlpha = 1; for (let i = 0; i < 3; i++) { const a = (((ch.h * 0.7 + i / 3) % 1) ** 1.4) * 1.3 + 0.1, p = new Path2D(); cadre(p, W / 2, H / 2, W * a, H * a); cadre(p, W / 2, H / 2, W * a * 0.86, H * a * 0.86); g.fillStyle = croix(i % 2 ? BLANC : C.or[0], 0.85, 30); g.fill(p, 'evenodd') } g.restore() },
      // les cadres se referment sur le chiffre, la couleur se renverse à chaque seconde
      chiffre(ch, n, f) {
        const P = [ORANGE, TURQUOISE, ROSE, ROUGE, TURQUOISE, ORANGE], c = P[n]
        g.fillStyle = rgb(c); g.fillRect(0, 0, W, H)
        for (let i = 0; i < 5; i++) { const a = 1.25 - lisse(f) * 0.62 - i * 0.13, p = new Path2D(); if (a < 0.42) continue; cadre(p, W / 2, H / 2, W * a, H * a); cadre(p, W / 2, H / 2, W * (a - 0.065), H * (a - 0.065)); g.fillStyle = croix(NOIR, 0.8, 26); g.fill(p, 'evenodd') }
        const z = H * 0.4; g.fillStyle = rgb(NOIR); g.fillRect(W / 2 - z * 1.1, H * 0.52 - z, 2.2 * z, 2 * z); g.fillStyle = rgb(c); ecrire(String(n), X(700), W / 2, H * 0.52, 1 + 0.08 * (1 - sort(f / 0.2)))
        g.fillStyle = croix(NOIR, 0.62, 20); g.fillRect(W / 2 - z * 1.1, H * 0.52 + z * 0.12, 2.2 * z, z * 0.88)
      },
      sommet(x, y, l, h, m) { g.fillStyle = croix([TURQUOISE, BLANC, ROSE][m], 0.9, 24); g.fillRect(x - l / 2, y, l, X(48)); g.strokeStyle = rgb(NOIR); g.lineWidth = X(8); g.strokeRect(x - l / 2, y + X(4), l, h + X(20)) },
      // le passage : un cadre s'ouvre par paliers depuis le centre
      ouvrir(p) { const c = new Path2D(), a = Math.ceil(sort(p) * 9) / 9 * 0.35 + lisse(p) * 0.7; cadre(c, W / 2, H / 2, W * a, H * a); return c },
      front(p) { const a = Math.ceil(sort(p) * 9) / 9 * 0.35 + lisse(p) * 0.7; [[1, TURQUOISE], [1.09, ROUGE], [1.18, ORANGE]].forEach(([z, c]) => { const q = new Path2D(); cadre(q, W / 2, H / 2, W * a * z * 1.09, H * a * z * 1.09); cadre(q, W / 2, H / 2, W * a * z, H * a * z); g.fillStyle = croix(c, 0.86, 26); g.fill(q, 'evenodd') }) },
    }
  })
}
